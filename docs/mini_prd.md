# Mini PRD: lead qualification and follow-up

## The problem

A small technology-services business gets enquiries from Instagram and its website. Today one
person reads each message, guesses how promising it is, copies details into a sheet and decides
whom to chase. It is slow and inconsistent, and good leads go cold while waiting.

## Users

- The owner or sales lead, who wants to spend time only on people likely to become projects.
- The person who handles enquiries day to day, who wants to stop copying details into a sheet.
- The enquirer, who wants a quick, polite answer and no pestering.

## What gets automated and what does not

Automated: capturing both channels into one record, finding duplicates, extracting need, budget,
timeline, authority and contact, scoring, saving, and sending a fixed-template reply (a booking
request for Hot, a call offer for Warm, one question when details are missing).

Handed to a person: complaints, legal wording, abuse, anyone asking for a human, any attempt to
manipulate the system, low-confidence leads after one question has been asked, leads with nobody
to ask, and leads that look like money plus authority but did not reach Hot. A lead that is
with a person is never answered by automation again.

Never automated: prices, discounts, availability, contract terms. Templates contain none of these.

## Success metrics

- Speed to lead: minutes from message to first reply. Target under 5 minutes for Hot leads, around the clock.
- Hot-lead capture rate: share of leads a person later calls Hot that the system also marked
  Hot or sent to review. Target 90% or more. On my held-out set it is 75% (3 of 4), too small to trust.
- Handover acceptance rate: share of handed-over leads a person agrees needed a human. Target 70% or
  more. If it is low, the guards are too jumpy.
- Duplicate rate in the CRM: share of leads that are the same person twice. Target under 2%.
- Opt-out compliance: messages sent after an opt-out. Target zero.
- Wasted-call rate: share of booked Hot calls that turn out not to be real leads. Watch this so the Hot bar does not slip.

## Risks

- Extraction mistakes in other languages or very messy messages. Mitigation: low confidence
  asks or hands over, and a person reviews a sample each week.
- Prompt injection and manipulated leads. Mitigation: code guards, injection flag always means a
  person, templates only.
- Over-messaging. Mitigation: 3 message cap, opt-out is final.
- Personal data. Mitigation: collect only what the message gives, mask logs, delete on request, synthetic data in tests.
- A wrong Hot or Cold label. Mitigation: confidence, hot-review guard, and every decision has a stored reason.
- Rule-based extraction will not cover real traffic. An LLM extractor is in the repo for that,
  but it needs testing on real messages before it replaces the rules.

## Not in version one

Reading replies in detail, real Instagram or WhatsApp sending, calendar booking, a dashboard, and
learning from which leads a person later won.
