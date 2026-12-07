"""Scoring rubric in code. The weights match docs/scoring_rubric.md.

A lead can be Hot only if it has a defined need AND a budget AND a timeline. That rule is
there because a score built from points alone can be pushed up by one very loud field.
"""
from .models import HOT, WARM, COLD

RUBRIC_VERSION = "rubric-v1"
LOW_CONFIDENCE = 0.55


def score_lead(f, has_email_or_phone, has_handle, text, spam=False):
    pts, signals = 0, []

    if f["need"]:
        pts += 20
        signals.append("need:" + f["need"])

    b = f["budget_inr"]
    if b is not None:
        if b >= 50000:
            pts += 25
            signals.append("budget>=50k")
        elif b >= 10000:
            pts += 15
            signals.append("budget 10k-50k")
        else:
            pts += 5
            signals.append("budget<10k")

    t = f["timeline_days"]
    if t is not None:
        if t <= 14:
            pts += 20
            signals.append("timeline<=2w")
        elif t <= 45:
            pts += 15
            signals.append("timeline<=6w")
        elif t <= 120:
            pts += 8
            signals.append("timeline<=4m")
        else:
            pts -= 5
            signals.append("no rush")

    if f["decision_maker"] is True:
        pts += 20
        signals.append("decision maker")
    elif f["decision_maker"] is False:
        pts -= 10
        signals.append("not decision maker")

    if has_email_or_phone:
        pts += 10
        signals.append("contact")
    elif has_handle:
        pts += 5
        signals.append("handle only")

    if f["company"]:
        pts += 5
        signals.append("company")

    cold = list(f["cold_signals"])
    if spam:
        cold.append("spam")
        pts -= 60
    pts -= min(70, 35 * len(f["cold_signals"]))
    for c in f["cold_signals"]:
        signals.append("cold:" + c)

    pts = max(0, min(100, pts))
    if pts >= 70 and f["need"] and b is not None and t is not None:
        label = HOT
    elif pts >= 35:
        label = WARM
    else:
        label = COLD

    # Hot-lead recall guard: warm by points, but it looks like money and authority.
    hot_review = label != HOT and bool(cold) is False and (
        (f["decision_maker"] is True and b is not None and b >= 50000)
        or (f["decision_maker"] is True and f["need"] and t is not None and t <= 14)
    )

    known = sum([bool(f["need"]), b is not None, t is not None, f["decision_maker"] is not None,
                 bool(has_email_or_phone)])
    conf = 0.35 + 0.12 * known
    if len(text.split()) < 6:
        conf -= 0.15
    if cold and label == COLD:
        conf += 0.2
    if cold and pts >= 50:
        conf -= 0.15  # signals disagree
    conf = round(max(0.2, min(0.95, conf)), 2)

    reason = "%s (%d pts): %s" % (label, pts, ", ".join(signals) if signals else "no usable signals")
    return {"label": label, "points": pts, "confidence": conf, "reason": reason,
            "signals": signals, "hot_review": hot_review, "rubric": RUBRIC_VERSION}
