# Task 5 Answers

## Q1

I would use partial transcripts, but only for safe early work. Every 200 ms update should first go through a light intent detector and a stability check. If the same intent keeps showing up for a few partials in a row, I would start read-only calls like customer profile, billing summary, and recent tickets. I would not generate the final AI reply, update records, or trigger escalation on unstable partial text.

The tradeoff is speed versus waste. Starting early reduces dead air and makes the system feel fast, especially on voice calls. The risk is that the customer changes direction mid-sentence, so the system may fetch the wrong data or prepare the wrong answer. To manage that, I would debounce updates, require minimum intent confidence, and treat partial transcripts as hints rather than truth. Final decisions should wait for the finished utterance.

## Q2

One problem is bad knowledge getting promoted because the customer liked the agent, not because the fix was correct. Over time, the system may store answers that sound good but do not solve the real issue. I would prevent this by requiring repeated success across many similar cases before adding anything to the knowledge base. I would also audit whether reused articles actually improve resolution rate.

The second problem is outdated advice. Billing rules, plans, outage processes, and cancellation policy can all change within six months. If old answers stay active, the AI may give wrong steps with high confidence. I would attach version tags and expiry dates to each article. If policy changes, the related articles should be disabled and reviewed before they can be used again.

## Q3

The AI should detect multiple high-risk signals: outage, repeat complaint, strong negative sentiment, and service cancellation. It should fetch customer context in parallel, then escalate immediately because `service_cancellation` is always handled by a human. The AI should not try to fully solve the issue on its own.

What it says: "I am sorry you have been without internet for four days and had to contact us multiple times. I am escalating this now so a senior agent can review your case and handle the cancellation request without making you repeat everything."

What it passes to the human: customer ID and phone, main intent `service_cancellation`, sentiment level, outage duration, recent ticket history, billing status, any live outage flag, and the exact customer words that triggered escalation. The handoff should also suggest the next step: review the repeated outage, confirm retention options if allowed, and process cancellation if the customer still wants it.

## Q4

The most important addition would be a policy guardrail layer between the model output and the customer. A model can sound confident while still giving the wrong refund promise, wrong troubleshooting step, or wrong cancellation flow. A guardrail makes sure only policy-safe responses are sent.

I would build it as a validator after generation. It would check intent, allowed actions, required disclosures, refund rules, and whether the case must be escalated. If a response breaks policy, the system should rewrite it or hand the case to a human. I would measure success by tracking policy-violation rate, supervisor corrections, and customer-impact errors. If those numbers drop without a huge rise in escalations, the change is working.
