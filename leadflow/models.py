"""Shared constants. The status flow lives here so code, not a prompt, decides what is allowed."""

NEW = "New"
QUALIFYING = "Qualifying"
SCORED = "Scored"
FOLLOWUP_SENT = "Follow-up Sent"
HANDED_OVER = "Handed Over"
CLOSED = "Closed"
OPTED_OUT = "Opted-out"

# status -> statuses it may move to
TRANSITIONS = {
    NEW: {QUALIFYING, SCORED, HANDED_OVER, OPTED_OUT, CLOSED},
    QUALIFYING: {QUALIFYING, SCORED, HANDED_OVER, OPTED_OUT, CLOSED},
    SCORED: {FOLLOWUP_SENT, HANDED_OVER, CLOSED, OPTED_OUT, QUALIFYING, SCORED},
    FOLLOWUP_SENT: {QUALIFYING, SCORED, HANDED_OVER, CLOSED, OPTED_OUT, FOLLOWUP_SENT},
    HANDED_OVER: {CLOSED, OPTED_OUT, HANDED_OVER},
    CLOSED: {QUALIFYING},  # a parked lead can come back if they write again
    OPTED_OUT: set(),  # final: nothing leaves this state
}

HOT, WARM, COLD = "Hot", "Warm", "Cold"

# Assumption (also in the README): 1 USD = 85 INR, used only to compare budgets.
USD_TO_INR = 85

MAX_AUTO_MESSAGES = 3  # per lead, ever


class InvalidTransition(Exception):
    pass
