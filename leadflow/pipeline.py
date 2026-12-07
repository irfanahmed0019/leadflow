"""The whole flow: capture -> guard -> dedupe -> qualify -> score -> store -> act.

process(payload) returns a small dict describing what happened, which the eval reads.
"""
import re

from . import actions, guard
from .extract import PROMPT_VERSION, RuleExtractor, extract_with_retry
from .models import (CLOSED, COLD, FOLLOWUP_SENT, HANDED_OVER, HOT, OPTED_OUT, QUALIFYING, SCORED, WARM)
from .normalize import normalize, normalize_email, normalize_phone
from .score import LOW_CONFIDENCE, score_lead
from .store import Store

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")


class Pipeline:
    def __init__(self, store=None, extractor=None, fallback=None):
        self.store = store or Store()
        self.fallback = fallback or RuleExtractor("v2")
        self.extractor = extractor or self.fallback

    def process(self, payload):
        """Run one webhook payload. Never raises: failures go to the error queue."""
        try:
            lead_in = normalize(payload)
        except Exception as err:
            self.store.queue_error(str(payload.get("event_id") or payload.get("submission_id")), "normalize", err, payload)
            self.store.commit()
            return {"route": "error_queue", "stage": "normalize"}
        key = lead_in["event_key"]
        try:
            out = self._run(lead_in, key)
            self.store.commit()
            return out
        except Exception as err:
            self.store.rollback()
            self.store.queue_error(key, "pipeline", err, payload)
            self.store.commit()
            return {"route": "error_queue", "stage": "pipeline", "error": str(err)[:200]}

    # ------------------------------------------------------------------
    def _run(self, lead_in, key):
        st = self.store
        seen = st.seen_event(key)
        if seen:  # idempotency: the same webhook twice changes nothing
            return {"route": "replay_ignored", "lead_id": seen["lead_id"], "new_lead": False, "merged": False}

        text = lead_in["text"]
        # contact details written inside the message count as identity keys
        text_email = normalize_email((EMAIL_RE.search(text) or [None])[0]) if EMAIL_RE.search(text) else None
        m = PHONE_RE.search(text)
        text_phone = normalize_phone(m.group(0)) if m else None
        email = lead_in["email"] or text_email
        phone = lead_in["phone"] or text_phone
        keys = [k for k in (
            "email:" + email if email else None,
            "phone:" + phone if phone else None,
            "ig:" + lead_in["handle"] if lead_in["handle"] else None) if k]

        lead_id = st.find_lead(keys)
        merged = lead_id is not None
        if not merged:
            lead_id = st.create_lead(lead_in)
            st.log(lead_id, "created", "source=" + lead_in["source"])
        else:
            st.log(lead_id, "merged", "new %s message matched existing lead" % lead_in["source"])
        st.add_keys(lead_id, keys)
        st.record_event(key, lead_id)
        lead = st.get(lead_id)

        # fill identity fields we did not have
        st.update(lead_id, email=lead["email"] or email, phone=lead["phone"] or phone,
                  handle=lead["handle"] or lead_in["handle"], company=lead["company"] or lead_in["company"],
                  name=lead["name"] or lead_in["name"], last_text=text)
        lead = st.get(lead_id)

        # ---- guards, plain code ----
        if lead["status"] == OPTED_OUT:
            st.log(lead_id, "ignored", "lead is opted out; no processing, no message")
            st.audit(key, text, "-", "-", "-", {}, "opted_out_already", "none")
            return self._result("opted_out", lead_id, merged, False)
        if lead["status"] == HANDED_OVER and not guard.is_opt_out(text) and not guard.is_sensitive(text):
            # a person owns this lead now: record the new message, do not auto-reply
            st.log(lead_id, "new_message", "lead is with a human; message stored, no automation")
            st.audit(key, text, "-", "-", "-", {}, "human_owned", "none")
            return self._result("human_owned", lead_id, merged, False)
        if guard.is_opt_out(text):
            st.set_status(lead_id, OPTED_OUT, "(opt-out request)")
            st.update(lead_id, owner="none")
            st.audit(key, text, "-", "-", "-", {}, "opt_out", "none")
            return self._result("opted_out", lead_id, merged, False)

        sensitive = guard.is_sensitive(text)
        clean, injected = guard.strip_injection(text)
        spam = guard.is_spam(text)
        flags = []
        if injected:
            flags.append("injection")
        if sensitive:
            flags.append("sensitive")
        if spam:
            flags.append("spam")
        if flags:
            st.update(lead_id, flags=str(flags))
            st.log(lead_id, "flags", ",".join(flags))

        if sensitive:
            st.update(lead_id, owner="human-review-queue")
            self._to_state(lead_id, HANDED_OVER, "(sensitive message)")
            st.audit(key, text, "-", "-", "-", {}, "sensitive_handover", "human")
            return self._result("sensitive_human", lead_id, merged, False, flags=flags)

        # ---- qualify ----
        fields, who, errors = extract_with_retry(self.extractor, self.fallback, clean)
        for e in errors:
            st.queue_error(key, "extract", e, {"lead": lead_id})
        old = lead["fields"]
        if old:  # merge: keep what we knew, take newer non-null values
            import json
            prev = json.loads(old)
            for k, v in fields.items():
                if v in (None, [], False) and prev.get(k) not in (None, []):
                    fields[k] = prev[k]
            fields["cold_signals"] = sorted(set(fields["cold_signals"]))
        status_now = st.get(lead_id)["status"]
        if status_now == "New":
            st.set_status(lead_id, QUALIFYING)
        elif status_now == CLOSED:
            st.set_status(lead_id, QUALIFYING, "(parked lead wrote again, reopened)")

        # ---- score ----
        lead = st.get(lead_id)
        sc = score_lead(fields, bool(lead["email"] or lead["phone"]), bool(lead["handle"]), clean, spam)
        import json
        st.update(lead_id, fields=json.dumps(fields), label=sc["label"], points=sc["points"],
                  confidence=sc["confidence"], reason=sc["reason"])
        self._to_state(lead_id, SCORED, "(%s, conf %.2f)" % (sc["label"], sc["confidence"]))
        st.log(lead_id, "scored", sc["reason"])

        # ---- act ----
        lead = st.get(lead_id)
        route = self._route(lead, fields, sc, injected, spam)
        action = self._act(lead, fields, sc, route, clean)
        st.audit(key, text, who, PROMPT_VERSION, sc["rubric"], {"fields": fields, "score": sc["points"],
                 "label": sc["label"], "confidence": sc["confidence"]}, route, action)
        return self._result(route, lead_id, merged, True, label=sc["label"], confidence=sc["confidence"],
                            fields=fields, flags=flags, points=sc["points"])

    # ------------------------------------------------------------------
    def _route(self, lead, f, sc, injected, spam):
        if injected:
            return "injection_human"  # an attempt to steer the score is never auto-handled
        if sc["label"] == HOT and sc["confidence"] >= LOW_CONFIDENCE:
            return "hot_booking"
        if sc["hot_review"]:
            return "hot_review"
        if sc["confidence"] < LOW_CONFIDENCE:
            if not (lead["email"] or lead["handle"]):
                return "human_review"  # nobody to ask
            already_asked = lead["status"] in (FOLLOWUP_SENT,) or self._asked_before(lead["id"])
            return "human_review" if already_asked else "clarify"
        if sc["label"] == WARM:
            return "warm_followup"
        return "cold_park"

    def _asked_before(self, lead_id):
        row = self.store.db.execute("SELECT 1 FROM outbox WHERE lead_id=? AND template='clarify'", (lead_id,)).fetchone()
        return bool(row)

    def _to_state(self, lead_id, new, why):
        cur = self.store.get(lead_id)["status"]
        if cur == new and new not in (SCORED, FOLLOWUP_SENT, HANDED_OVER, QUALIFYING):
            return
        self.store.set_status(lead_id, new, why)

    def _send_once(self, lead, template, fields, missing=None):
        st = self.store
        lead = st.get(lead["id"])
        if not actions.can_message(lead):
            st.log(lead["id"], "no_message", "rate limit or opted out")
            return "blocked"
        sent = st.db.execute("SELECT 1 FROM outbox WHERE lead_id=? AND template=?", (lead["id"], template)).fetchone()
        if sent:
            st.log(lead["id"], "no_message", "template %s already sent" % template)
            return "already_sent"
        channel = "email" if lead["email"] else ("instagram_dm" if lead["handle"] else "none")
        st.send(lead["id"], template, channel, actions.render(template, lead, fields, missing))
        return "sent:" + template

    def _act(self, lead, f, sc, route, clean):
        st, lid = self.store, lead["id"]
        if route == "hot_booking":
            st.update(lid, owner="sales-team")
            res = self._send_once(lead, "hot_booking", f)
            self._to_state(lid, FOLLOWUP_SENT if res.startswith("sent") else HANDED_OVER, "(hot)")
            return res
        if route in ("hot_review", "injection_human", "human_review"):
            st.update(lid, owner="human-review-queue")
            self._to_state(lid, HANDED_OVER, "(%s)" % route)
            return "handover"
        if route == "clarify":
            miss = actions.missing_fields(f, bool(lead["email"] or lead["phone"]))
            st.update(lid, owner="auto")
            res = self._send_once(lead, "clarify", f, miss)
            self._to_state(lid, QUALIFYING, "(waiting for reply; scored conservatively)")
            return res
        if route == "warm_followup":
            st.update(lid, owner="sales-team")
            res = self._send_once(lead, "warm_followup", f)
            self._to_state(lid, FOLLOWUP_SENT if res.startswith("sent") else HANDED_OVER, "(warm)")
            return res
        # cold: park. A single low-touch note only if it is a real person (has no spam/cold flags we trust)
        st.update(lid, owner="parked")
        self._to_state(lid, CLOSED, "(cold, parked)")
        return "parked"

    def _result(self, route, lead_id, merged, scored, **extra):
        out = {"route": route, "lead_id": lead_id, "merged": merged, "new_lead": not merged, "scored": scored}
        out.update(extra)
        return out
