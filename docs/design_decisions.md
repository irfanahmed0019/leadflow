# Design decisions, in plain words

Each entry says what I chose, why, and what it costs. This is the file to read before the
walkthrough.

Rules first, model second. The assignment wants an AI agent, but the parts that must never go
wrong (opt-out, status moves, message cap, injection) are plain code. A model can be talked
into things. A regular expression and a transition table cannot. The model's job is only to
fill a JSON schema from text.

One schema with a validator. Extraction output is checked key by key, with types and ranges.
If it fails, the model gets one repair message that shows the error. If it still fails, we retry,
and then the rule extractor answers. This was chosen because malformed output is the most common
LLM failure and it should not stop a lead from being processed.

Deduplication on identity keys. Email, the last 10 digits of a phone number, and the Instagram handle each
map to a lead. The identity is also read out of the message text, because an Instagram DM often
contains an email or number. Cost: two different people sharing a phone number would merge. I
accepted that for a small business.

Idempotency by event key. The key is source plus the platform's event id. The check and the
write happen in one transaction, and a failed event is not marked as seen, so a retry of the
same webhook after an error still works. There is a test for this.

Hot needs three fields. Without that rule one loud field (a huge budget in a one-line message)
could make a Hot lead. With it, Hot means we know what, how much and when.

Confidence is separate from score. A lead can score low because it is cold or because we know
nothing. Those need different handling: Cold is parked, unknown gets a question. Confidence is
how many of the five key facts we know, with a penalty for very short messages.

Hot-review guard. Protecting Hot recall is worth a few extra human looks. The guard only fires
when there are no cold signals, and only for named decision makers with money or urgency.

Injection is flagged, not scored away. I cut the instruction-like sentence out and still score
the rest, but the lead always goes to a person. If I only removed the sentence, an attacker could
learn what passes. If I rejected the lead, I would lose a real enquiry that happens to include odd wording.

Fixed templates. No generated text goes to a lead. This avoids invented prices and promises, and
it makes every outgoing message reviewable in advance. Cost: the messages are plain.

Simulated delivery. Messages are written to a table. I had no sending accounts and I did not
want to message real people during testing. The real sender is one function to swap in.

Held-out set. I tuned the v2 rules while writing the first dataset, so I wrote a second set
afterwards and ran it once. The gap between the two (93.9% vs 84.6% label accuracy) is the
size of my own overfitting.

SQLite. It is accepted by the brief, needs no setup, and makes the whole thing runnable from a
clone. Supabase would be the next step once more than one process writes.

Where the numbers come from. Weights and thresholds in the rubric are my judgement. 1 USD = 85
INR is an assumption. The 0.55 confidence line sits between "one fact known" and "two facts
known" for a message of normal length. The 3-message cap is a rule of thumb.
