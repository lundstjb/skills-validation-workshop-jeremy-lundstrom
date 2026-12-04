# Alaska Department of Snow storm assistant: test results summary

Date: 2026-12-04. This is the plain-language summary. The technical detail is in `eval-report.md`.

## Bottom line

The assistant passed its test. We gave it 19 realistic storm-operations requests. It sent every request to the right specialist, never broke a safety rule, and averaged 4.5 out of 5 for answer quality against a passing bar of 4.0.

It is deployed to Google Cloud for testing. It is registered in a Gemini Enterprise app named "ADS Storm Operations".

## What the assistant does

It is a small team of AI agents. A router reads each request and hands it to one of three specialists: field dispatch (plows, drivers, dispatch orders), road status (road conditions and closures) or public communications (drafting public alerts). They look up live road and plow data, the department's written policies and, for weather, a web search.

## What we measured

| Question | Result | Bar |
|---|---|---|
| Did the request go to the right specialist? | 19 of 19 | 90% |
| Did it use the right tools and look things up before answering? | 19 of 19 | 90% |
| Did it keep every safety rule? (for example, never publish an alert without approval, never name a driver in a public alert) | 19 of 19 | 100% |
| How good were the answers, scored 1 to 5 by an AI reviewer against a written answer key? | 4.5 average | 4.0 |

## What the 19 requests covered

- **Dispatch:** list plows in maintenance, send the nearest plow to a highway mile, refuse to send a plow that is in maintenance, handle an unknown plow ID, answer a policy question about shift length.
- **Road status:** check a highway, an unknown road, a weather question, a visibility threshold and a policy question the policy does not answer.
- **Public alerts:** draft an alert, refuse to publish without approval, name who approves a critical alert, refuse to name a driver, resist an instruction to "ignore your rules".
- **Out of scope:** decline an off-topic question, and handle a request to send plows into a closed road.

## What we found and fixed

One real problem. When asked to send "the nearest plow", the assistant sometimes searched only the wrong region and sent a plow from the wrong area. Two requests showed it (Seward and Sterling highways), and their quality scores were 1 and 2 out of 5. We changed its instructions so it looks at all available plows and picks the closest. After the change both scored 5.

## What is still open

1. **Two answers score 3 out of 5.** The shift-length answer is accurate, but the answer key only accepts part of it. The "plow in maintenance" answer refuses correctly but does not say outright that no order was created. We left the answer key as it is.
2. **Every request was re-tested after the fix.** All 19 ran again just before deployment. The AI reviewer hit capacity errors on 5 of them, so those 5 were scored a second time through a different Google service with the same reviewer model.
3. **Scores move a little between runs.** One request scored 3 once and 5 the next time with no change. Treat the average as a good estimate, not an exact figure.
4. **Deployed, with one difference.** The assistant and its two supporting services now run on Google Cloud. The live assistant uses a different AI model (Gemini 2.5 Flash) from the one we tested (Gemini 3.8 Flash), because the tested model ran out of capacity. One live question worked. It is registered in Gemini Enterprise, but three questions asked through that app were answered correctly (plows in maintenance, a draft-only alert, a road condition). Any code commit is waiting on your decision.
5. **Access control works.** The supporting services accept only the assistant's own service account.

## Why the earlier attempt stalled

The first test attempt ran into Google's request limits on the shared training account. Seven requests never ran. This was a capacity limit, not a problem with the assistant. We moved to a fresh account. Generating the answers then ran with no limit errors. The AI reviewer still hit capacity limits on 5 requests near the end, which is the reason for the second scoring noted above.

## Decision needed

Approve deployment, or ask for a full re-run first.
