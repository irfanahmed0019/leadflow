"""Follow-up messages. Fixed templates only: nothing here invents a price, a date or a promise.
Messages are logged to the outbox table (simulated delivery); see README for why."""
import re

from .models import MAX_AUTO_MESSAGES

TEMPLATES = {
    "hot_booking": (
        "Hi {name}, thanks for getting in touch about {need}. We would like to set up a short consultation call "
        "on Google Meet or Microsoft Teams. Reply with two or three times that suit you and we will confirm one."),
    "warm_followup": (
        "Hi {name}, thanks for your message about {need}. A good first step is a short call to understand what you "
        "need. If that sounds useful, tell us when you are free and we will set it up."),
    "clarify": (
        "Hi {name}, thanks for reaching out. So we can point you to the right person, could you tell us {questions}?"),
    "cold_nurture": (
        "Hi {name}, thanks for your message. If you want to talk about a project later, reply here and "
        "we will pick it up."),
}

QUESTIONS = {
    "need": "what you would like us to build or fix",
    "budget": "a rough budget range",
    "timeline": "when you would like to start",
    "contact": "the best email or phone number to reach you",
}


def safe_name(name):
    """Names come from untrusted forms. Take the first word, keep letters only, keep it short."""
    parts = (name or "").split()
    first = re.sub(r"[^A-Za-z\u00C0-\u024F.'-]", "", parts[0])[:20] if parts else ""
    return first or "there"


def can_message(lead):
    return lead["status"] != "Opted-out" and lead["auto_msgs"] < MAX_AUTO_MESSAGES


NEED_PHRASE = {
    "mobile app": "a mobile app", "ai chatbot": "an AI chatbot", "automation/crm": "automation or a CRM",
    "website": "a website", "marketing": "marketing", "software": "a custom software tool",
}


def render(template, lead, fields, missing=None):
    need = NEED_PHRASE.get(fields.get("need"), "your project")
    text = TEMPLATES[template].format(
        name=safe_name(lead["name"]), need=need,
        questions=" and ".join(QUESTIONS[m] for m in (missing or [])[:2]) or "a bit more about what you need")
    return text


def missing_fields(fields, has_contact):
    miss = []
    if not fields["need"]:
        miss.append("need")
    if fields["budget_inr"] is None:
        miss.append("budget")
    if fields["timeline_days"] is None:
        miss.append("timeline")
    if not has_contact:
        miss.insert(0, "contact") if len(miss) < 2 else None
    return miss
