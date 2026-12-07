# Scoring rubric (rubric-v1)

Hot, Warm and Cold are about one question: how likely is this person to become a paying
project, and how soon should a human spend time on them? For a small services business the cost
of missing a Hot lead is high (a good project goes to whoever answers first) and the cost of a
wasted call on a Cold lead is low. So the rubric protects Hot recall and accepts some extra
Warm leads.

## Signals and weights

| Signal | Points |
|---|---|
| A defined need (website, app, chatbot, automation or CRM, marketing, custom software) | +20 |
| Budget 50,000 INR or more | +25 |
| Budget 10,000 to 49,999 INR | +15 |
| Any smaller budget | +5 |
| Timeline 14 days or less | +20 |
| Timeline up to 45 days | +15 |
| Timeline up to 120 days | +8 |
| Says there is no rush | -5 |
| Decision maker (founder, CEO, owner, director, "my business") | +20 |
| Clearly not the decision maker (intern, "my boss asked") | -10 |
| Email or phone | +10 |
| Instagram handle only | +5 |
| Company named | +5 |
| Each cold signal (student, just browsing, wants it free, job seeker, selling to us) | -35, up to -70 |
| Spam | -60 |

Points are limited to 0 to 100.

## Labels

- Hot: 70 points or more, and the lead has a need, a budget and a timeline.
- Warm: 35 to 69 points, or 70 or more without all three of need, budget and timeline.
- Cold: under 35 points.

The three-field rule exists because points alone can be pushed up by one field.

## Confidence

Start at 0.35. Add 0.12 for each of need, budget, timeline, decision-maker known, contact present.
Take off 0.15 for a message under 6 words. Add 0.2 for a Cold label backed by cold signals. Take
off 0.15 if cold signals and a high score disagree. Limit to 0.2 to 0.95. Under 0.55 counts as
low confidence and the lead is asked a question or sent to a person.

## Hot-review guard

A lead that is not Hot and has no cold signals goes to a person if it is a named decision maker
with a budget of 50,000 INR or more, or a named decision maker with a need and a timeline of 14
days or less. This is the main protection for Hot recall.

## Why these numbers

The weights are my judgement, not fitted to data. Budget and timeline are the two things that
separate a real project from a conversation, so together they carry 45 points. Authority carries
20 because an enquiry without the buyer in it still turns into a long chase. I chose 70 as the
Hot line so that a lead needs at least four strong signals. I have not tuned the numbers
beyond the checks in `docs/evaluation_report.md`, and with 56 leads they would not support a fine
adjustment anyway.
