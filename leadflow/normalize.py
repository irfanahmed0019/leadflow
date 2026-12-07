"""Turn an Instagram-style or website-style payload into one lead schema."""
import re


def _digits(s):
    return re.sub(r"\D", "", s or "")


def normalize_phone(raw):
    d = _digits(raw)
    return d[-10:] if len(d) >= 10 else None


def normalize_email(raw):
    return raw.strip().lower() if raw and "@" in raw else None


def normalize(payload):
    """Return a dict: source, event_key, name, email, phone, handle, company, text, received_at."""
    src = payload.get("source")
    if src == "instagram":
        user = payload.get("from") or {}
        handle = (user.get("username") or "").lstrip("@").lower() or None
        return {
            "source": "instagram",
            "event_key": "instagram:" + str(payload.get("event_id")),
            "kind": payload.get("type", "dm"),
            "name": user.get("name"),
            "email": None,
            "phone": None,
            "handle": handle,
            "company": None,
            "text": (payload.get("text") or "").strip(),
            "received_at": payload.get("timestamp"),
        }
    if src == "website":
        return {
            "source": "website",
            "event_key": "website:" + str(payload.get("submission_id")),
            "kind": "form",
            "name": payload.get("name"),
            "email": normalize_email(payload.get("email")),
            "phone": normalize_phone(payload.get("phone")),
            "handle": None,
            "company": payload.get("company"),
            "text": (payload.get("message") or "").strip(),
            "received_at": payload.get("submitted_at"),
        }
    raise ValueError("unknown source: %r" % src)
