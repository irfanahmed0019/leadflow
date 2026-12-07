# Reflection

What works: the structure. Duplicates merge across channels, a repeated webhook does nothing,
opt-out is final, a message that tries to steer the score gets no automatic reply, and failures
go to a queue instead of crashing. These are checked by tests, not just by the evaluation.

What is weak: the extraction. It is a set of rules that I wrote, and the held-out run shows it. It
reads numbers and a few Hinglish words but it misses anything phrased in a way I did not think
of ("a couple of months", an owner who never says "owner"). Hot recall on the held-out set was 3 of
4. The set is 15 leads, so that figure could easily be 50% or 100% on different data.

What I did not get to: running a real LLM. The LLM path is written, schema-checked and tested
with a fake model for the malformed-JSON case, but I do not know its accuracy, cost or latency.
Those numbers are missing from the report because I do not have them, not because they are good.

Cost and latency: with rules, zero cost and under a millisecond per lead. With an LLM I would
expect one call per lead, so a second or two and a fraction of a cent, plus a retry now and then.

What I would do next, in order:
1. Run the LLM extractor on the 56 leads, then on a few hundred real, anonymised messages, and compare it with the rules on the same labels.
2. Give clarifying questions real reply handling, so a lead that answers moves on instead of being treated as a new message.
3. Replace the simulated outbox with a real sender and a real meeting link, behind a flag.
4. Track who accepted or rejected each handover and use it to adjust the review rules.
5. Add a small dashboard for the review queue.
