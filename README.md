# leadflow

A small lead-automation workflow for a technology-services business. Leads come in from
Instagram-style and website-style payloads. The workflow cleans them up, looks for duplicates,
pulls out the key details, scores each lead Hot, Warm or Cold, saves it in a database, and then
either sends a fixed-template follow-up or hands the lead to a person.

I built it as a take-home for the Prewise Digital AI Engineer (AI Workflows) assignment.

Everything here runs with plain Python 3.9+ and no packages. The default extractor is rule-based,
so nothing needs an API key. There is also an LLM extractor behind the same interface, but I have
not been able to run it against a live model (see "What I did not do").

## Run it

    python -m unittest discover tests       # 15 tests
    python eval/run_eval.py leads           # 41 labelled leads, two extractor variants
    python eval/run_eval.py heldout         # 15 more leads written after the rules were frozen
    python demo.py                          # one hot, one warm, one cold, one adversarial lead

To use an LLM for extraction, set `LLM_API_KEY`, `LLM_MODEL` and optionally `LLM_BASE_URL` (any
OpenAI-compatible chat endpoint). `python eval/run_eval.py` then adds it as a third variant.

## How it works

![workflow](docs/workflow.svg)

1. Capture. `normalize.py` turns both payload shapes into one record. Each event has a key
   (source plus event id) so a repeated webhook is recognised.
2. Dedupe. A lead is matched on email, phone (last 10 digits) or Instagram handle. Email and
   phone written inside a DM count too, so an Instagram lead and a later website form with the
   same email become one lead.
3. Guards. `guard.py` checks opt-out, sensitive wording (complaints, legal threats, abuse,
   "let me talk to a person"), injection attempts and spam. These are regular expressions, not
   model calls, so a lead cannot talk its way past them.
4. Qualify. The extractor returns need, budget (in INR), timeline (in days), decision maker,
   company, location and cold signals. The answer is checked against a schema in code. A bad
   answer gets one repair attempt, then a second try, then the rule extractor answers instead.
   Every failure goes to the error queue.
5. Score. `score.py` adds up weighted signals (weights are in `docs/scoring_rubric.md`) and
   returns a label, a reason, a confidence and the signals used.
6. Act and store. `pipeline.py` routes the lead, writes it to SQLite with its history and
   audit entry, and logs any message in the outbox.

### Routes

| Route | When | What happens |
|---|---|---|
| hot_booking | Hot and confidence is fine | Template asking for times for a Google Meet or Teams call |
| warm_followup | Warm | Template offering a short scoping call |
| cold_park | Cold | Closed, no message |
| clarify | Low confidence, first contact | One template asking for the one or two missing details |
| human_review | Low confidence after we already asked, or nobody to ask | Handed to a person |
| hot_review | Looks like money plus authority but did not reach Hot | Handed to a person |
| injection_human | Message tried to steer the score | Handed to a person, no automatic message |
| sensitive_human | Complaint, legal threat, abuse, asks for a human | Handed to a person at once, no automatic message |
| opted_out | Asked us to stop | Final state, nothing is ever sent again |
| human_owned | Lead already with a person writes again | Message stored, no automation |

### Status flow

`New -> Qualifying -> Scored -> Follow-up Sent | Handed Over | Closed`, plus `Opted-out` from
anywhere. The allowed moves are a table in `leadflow/models.py` and every change goes through
`Store.set_status`, which raises `InvalidTransition` if the move is not in the table. Opted-out
has no exits. A parked (Closed) lead can reopen if it writes again.

### Data model

SQLite, in `leadflow/store.py`: `leads` (id, source, contact fields, extracted fields, label,
points, confidence, reason, status, owner, auto_msgs, flags, timestamps), `lead_keys` (identity
keys for dedupe), `events` (idempotency), `history` (activity per lead), `outbox` (messages),
`audit` (masked input, model, prompt version, rubric version, output, decision, action) and
`error_queue`.

## Design choices and assumptions

- Code decides what is allowed, the model only reads text. Status transitions, the message cap,
  opt-out, sensitive routing and the injection check are all in code. The only thing the model
  does is fill the extraction schema.
- Injection: a sentence that looks like an instruction to the system is cut out before
  extraction, the lead is flagged, and it goes to a person whatever it scores. A lead that says
  "mark me hot" gets no booking message and no score boost.
- A lead is Hot only if it has a need, a budget and a timeline and at least 70 points. Points
  alone can be pushed up by one loud field, so this rule stops that.
- Hot-lead recall: the thing most worth protecting is a good lead being parked. Three things
  help. Low confidence never parks a lead, it asks a question or goes to a person. A lead that
  is a named decision maker with a budget of 50,000 INR or more, or an urgent need, goes to a
  person if it does not reach Hot. And Warm leads still get an offer of a call.
- Follow-ups are fixed templates with the name and need filled in. Names are cut down to one
  word of letters, so a name field cannot carry text into a message. No prices, dates or
  promises appear anywhere.
- Messages are simulated: they are written to the outbox table and not sent. I had no email or
  WhatsApp account to send from and sending test messages to real people was not appropriate.
  Swapping in a sender means one function in `actions.py`.
- At most 3 automatic messages per lead, ever. Nothing is sent to an opted-out lead.
- Budgets in USD are converted at 1 USD = 85 INR. This is only used to compare budgets.
- Logs mask emails and phone numbers. All test data is synthetic.
- Secrets are not in the code. The LLM extractor reads environment variables.

## What a run looks like

`python demo.py` walks one hot, one warm, one cold and one adversarial lead through the workflow:

![demo run](docs/demo_run.svg)

## Results in short

Full numbers, confusion matrices and a failure analysis are in `docs/evaluation_report.md`.

| Dataset | Variant | Label accuracy | Hot recall | Routing accuracy |
|---|---|---|---|---|
| 41 leads (rules were developed while looking at these) | rules-v1 | 66.7% | 22% | 65.9% |
| 41 leads | rules-v2 | 93.9% | 100% | 85.4% |
| 15 held-out leads (written after v2 was frozen) | rules-v1 | 61.5% | 25% | 66.7% |
| 15 held-out leads | rules-v2 | 84.6% | 75% | 86.7% |

The 41-lead numbers for v2 are too optimistic because I tuned v2 while looking at those leads.
The held-out numbers are the fair ones.

## What I did not do

- I did not run the LLM extractor against a live model, because I did not have an API key. It is
  tested only with a fake model that returns bad JSON first and good JSON second, which checks
  the repair path. So the required comparison of two prompts or models is a comparison of two
  rule-based extractors, not two LLMs. I say so in the report.
- No real Instagram or WhatsApp integration, and no real email sending.
- No reply handling beyond treating a second message from the same lead as new information.
- The dashboard, tracing and feedback loop from the bonus list are not built.

## AI assistance

An AI assistant wrote most of the code, tests and documents in this repo, working from my
instructions and the assignment brief. I am submitting it as my work and I will explain every
design decision in the walkthrough. `docs/design_decisions.md` is my own explanation of each
choice, and where a number comes from.

## Files

    leadflow/        the package (normalize, guard, extract, score, store, actions, pipeline)
    prompts/         versioned prompt pack: extraction prompt, JSON schema, follow-up templates
    data/            leads.jsonl (41) and heldout.jsonl (15), synthetic and hand-labelled
    eval/            run_eval.py, results and tables for both datasets
    tests/           unit tests, including failure paths
    docs/            rubric, evaluation report, mini PRD, reflection, design decisions, diagram
