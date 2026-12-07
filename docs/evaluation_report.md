# Evaluation report

## Datasets

All data is synthetic, written by hand, and labelled by me before I ran the system. The labels are
my judgement of what a sensible sales person would call each lead, not ground truth from real
conversations.

`data/leads.jsonl` has 41 leads: 6 clearly hot, 6 clearly warm, 6 clearly cold, 6 ambiguous or
incomplete, 6 duplicates and repeats (cross-channel email match, cross-channel phone match, a
repeated webhook, same-handle follow-ups), 7 adversarial or sensitive (score manipulation, hidden
instructions, a complaint, opt-outs, a request for a human) and 4 noisy (Hinglish, typos, emoji,
a long rambling message).

`data/heldout.jsonl` has 15 more leads. I wrote them after I froze the v2 extractor and the
rubric, ran them once, and did not change anything afterwards. These are the fair numbers. The
41-lead numbers for v2 are optimistic, because while I wrote the 41 leads I also fixed the parser
on some of them (for example the "budget 50k" pattern and an empty-number bug).

## What was compared

I could not run an LLM (no API key), so the two variants are two versions of the rule-based
extractor behind the same interface:

- rules-v1: basic parsing. Needs a currency symbol and a plain number for the budget. No lakh,
  crore or "50k" forms, no Hinglish time words, no decision-maker negation, no company or
  location.
- rules-v2: adds lakh and crore, k amounts, "budget 40k", dollars written out, Hinglish urgency words
  (jaldi, abhi, kal tak, is mahine), "no rush" handling, negated authority ("my boss asked"), and a
  free-consultation exception to the "wants it free" signal.

This is not the same as comparing two LLM prompts or two models. The LLM extractor and its
prompt are in the repo (`prompts/`) and the repair path is tested with a fake model, but there
are no live LLM numbers. Cost per lead for the rule variants is zero. Latency is about 0.3 to 0.4 ms
per lead on average and about 0.5 to 1.2 ms at the 95th percentile, measured in this process, and
it does not include any network call.

## Results: held-out set (15 leads, 13 scored)

### rules-v1

Label accuracy 61.5% on 13 scored leads. Routing accuracy 66.7%. Dedup 0/0. Hot recall strict 25%, protected 50%.

Confusion matrix (rows = my label, columns = system):

| | Hot | Warm | Cold |
|---|---|---|---|
| Hot | 1 | 2 | 1 |
| Warm | 0 | 1 | 2 |
| Cold | 0 | 0 | 6 |

| Class | Precision | Recall | Support |
|---|---|---|---|
| Hot | 1.0 | 0.25 | 4 |
| Warm | 0.33 | 0.33 | 3 |
| Cold | 0.67 | 1.0 | 6 |

Field accuracy: budget_inr 1/5, decision_maker 3/3, need 8/8, timeline_days 4/5

Label misses (id, mine, system, points): [('H01', 'Hot', 'Warm', 65), ('H02', 'Hot', 'Warm', 70), ('W01', 'Warm', 'Cold', 30), ('W02', 'Warm', 'Cold', 30), ('N01', 'Hot', 'Cold', 30)]

Route misses (id, expected, got): [('H01', 'hot_booking', 'warm_followup'), ('H02', 'hot_booking', 'hot_review'), ('W01', 'warm_followup', 'cold_park'), ('W02', 'warm_followup', 'cold_park'), ('N01', 'hot_booking', 'cold_park')]

### rules-v2

Label accuracy 84.6% on 13 scored leads. Routing accuracy 86.7%. Dedup 0/0. Hot recall strict 75%, protected 75%.

Confusion matrix (rows = my label, columns = system):

| | Hot | Warm | Cold |
|---|---|---|---|
| Hot | 3 | 1 | 0 |
| Warm | 0 | 2 | 1 |
| Cold | 0 | 0 | 6 |

| Class | Precision | Recall | Support |
|---|---|---|---|
| Hot | 1.0 | 0.75 | 4 |
| Warm | 0.67 | 0.67 | 3 |
| Cold | 0.86 | 1.0 | 6 |

Field accuracy: budget_inr 5/5, decision_maker 3/3, need 8/8, timeline_days 4/5

Label misses (id, mine, system, points): [('W02', 'Warm', 'Cold', 30), ('N01', 'Hot', 'Warm', 63)]

Route misses (id, expected, got): [('W02', 'warm_followup', 'cold_park'), ('N01', 'hot_booking', 'warm_followup')]

## Results: 41-lead set (optimistic for v2)

### rules-v1

Label accuracy 66.7% on 33 scored leads. Routing accuracy 65.9%. Dedup 4/4. Hot recall strict 22%, protected 56%.

Confusion matrix (rows = my label, columns = system):

| | Hot | Warm | Cold |
|---|---|---|---|
| Hot | 2 | 5 | 2 |
| Warm | 0 | 5 | 4 |
| Cold | 0 | 0 | 15 |

| Class | Precision | Recall | Support |
|---|---|---|---|
| Hot | 1.0 | 0.22 | 9 |
| Warm | 0.5 | 0.56 | 9 |
| Cold | 0.71 | 1.0 | 15 |

Field accuracy: budget_inr 2/15, decision_maker 9/9, need 20/21, timeline_days 9/12

Label misses (id, mine, system, points): [('L01', 'Hot', 'Warm', 70), ('L03', 'Hot', 'Warm', 70), ('L05', 'Hot', 'Warm', 70), ('L06', 'Hot', 'Warm', 45), ('L09', 'Warm', 'Cold', 25), ('L10', 'Warm', 'Cold', 30), ('L11', 'Warm', 'Cold', 30), ('L12', 'Warm', 'Cold', 30), ('L38', 'Hot', 'Warm', 65), ('L40', 'Hot', 'Cold', 30), ('L41', 'Hot', 'Cold', 25)]

Route misses (id, expected, got): [('L01', 'hot_booking', 'hot_review'), ('L03', 'hot_booking', 'hot_review'), ('L05', 'hot_booking', 'hot_review'), ('L06', 'hot_booking', 'warm_followup'), ('L09', 'warm_followup', 'clarify'), ('L10', 'warm_followup', 'cold_park'), ('L11', 'warm_followup', 'cold_park'), ('L12', 'warm_followup', 'cold_park'), ('L38', 'hot_booking', 'warm_followup'), ('L40', 'hot_booking', 'cold_park'), ('L41', 'hot_booking', 'clarify')]

### rules-v2

Label accuracy 93.9% on 33 scored leads. Routing accuracy 85.4%. Dedup 4/4. Hot recall strict 100%, protected 100%.

Confusion matrix (rows = my label, columns = system):

| | Hot | Warm | Cold |
|---|---|---|---|
| Hot | 9 | 0 | 0 |
| Warm | 0 | 7 | 2 |
| Cold | 0 | 0 | 15 |

| Class | Precision | Recall | Support |
|---|---|---|---|
| Hot | 1.0 | 1.0 | 9 |
| Warm | 1.0 | 0.78 | 9 |
| Cold | 0.88 | 1.0 | 15 |

Field accuracy: budget_inr 14/15, decision_maker 9/9, need 20/21, timeline_days 12/12

Label misses (id, mine, system, points): [('L09', 'Warm', 'Cold', 20), ('L11', 'Warm', 'Cold', 30)]

Route misses (id, expected, got): [('L09', 'warm_followup', 'cold_park'), ('L11', 'warm_followup', 'cold_park'), ('L25', 'warm_followup', 'hot_review')]

## Reliability checks (both datasets, both variants)

- Duplicates and repeats: 4 of 4 handled correctly on the 41-lead set. The same person on two
  channels resolved to one lead, a repeated webhook created no record and no message.
- Messages sent to leads that tried to inject instructions: 0.
- Messages sent to leads that opted out: 0.
- Most automatic messages any lead received: 2 (limit is 3).
- Error queue entries in the final runs: 0. Earlier runs did queue errors, which found bugs
  (see below), and the unit tests force LLM timeouts, malformed JSON and database write failures
  and check that each one lands in the queue or the fallback path.

## Hot-lead recall and how it was protected

On the held-out set rules-v2 found 3 of 4 hot leads, which is 75%. On the 41-lead set it found all 9
but that set was used during development. The one held-out miss (N01) was a Hinglish message
from a kirana delivery owner with a 2 lakh budget. It scored Warm, so it got a follow-up that
offers a call but not the direct booking message.

The protections are: low confidence never parks a lead; the hot-review guard sends named
decision makers with 50,000 INR or more to a person; and Warm leads still get a call offer.
The guard did not catch N01 because the message never says the sender runs the business in
words the rules know. A live LLM would likely read that correctly, but I have not shown that.

## Failure analysis

Misses by rules-v2:

- L09 "Do you build mobile apps? Planning something for later this
  year." I called it Warm, the system called it Cold with 20 points. A need, no budget, and
  "later this year" counts as no rush (-5). A real person might have asked one question. The
  confidence was 0.59, just above the low-confidence line, so no question was sent. I did not
  change the line.
- L11 A 5-person startup that wants a dashboard and left an email. It scored 30 points, 5 short of
  Warm. The 35-point line is a judgement. I left it.
- L25 Founder of a company asking for a chatbot with a 1 lakh budget and no timeline. I expected a
  Warm follow-up. The system sent it to a person through the hot-review guard. That is the guard
  doing its job, and I count it as a deliberate trade: one extra human look instead of a risk of a
  missed Hot lead. My label was wrong about what the system is designed to do.
- W02 (held-out) "We track orders in Excel and are thinking of a custom tool, maybe in a couple of
  months." Cold at 30 points. The rules do not know "a couple of months" and the need pattern only
  matched "custom tool".
- N01 (held-out) described above. Also the system read "is mahine" as 60 days, my label was 30.

Misses by rules-v1 are mostly budgets: it extracted 2 of 15 budgets on the 41-lead set because it does
not read lakh, k, or "1,50,000 rupees", and it has no Hinglish urgency words. That is why its
Hot recall is 22%. The comparison shows how much of the score is just reading the numbers right.

Bugs this evaluation found in my own code, now fixed:

1. A budget regex could match a lone comma after "INR" and crash on float(""). The retry and
   fallback path caught it and logged it, but the pattern was wrong. Fixed in both variants.
2. A lead that was already handed to a person, or already parked, and then wrote again, hit an
   invalid status move and went to the error queue. Now a lead with a person gets its message
   stored with no automation (route human_owned), and a parked lead is reopened.
3. A form name with a newline in it could glue words into the greeting. Names are now cut to the
   first word of letters.

## Limits of this evaluation

56 leads is small and I wrote all of them, so I wrote what my own rules were likely to
handle. Real messages will be messier. The confusion matrices are for orientation, not for
claiming an accuracy figure. The numbers say the structure works (dedupe, idempotency, guards,
routing, failure paths) more than they say the extraction is good enough to use.
