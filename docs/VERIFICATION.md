# Verification log

## Refund timing and session analytics · 1224c47 · 31 December 2026

Before the fix, a warranty answer counted as a failure because its citation included “Escalate repair requests.” The trace now uses the number of retrieved sections for policy questions. A payment timing question uses Payments §2, while the deadline to request a refund still uses Refunds §1.

- `python evaluate.py` passed 35/35 offline, including 15/15 mandatory. The evaluation cases and scoring were unchanged.
- `python -m unittest` passed 36/36. The analytics regression checked three successful answers containing escalation language and three actual escalations.
- Local `smoke.py` passed over TLS 1.3 with a temporary certificate and secure cookies. The two isolated sessions covered timeout reconciliation, concurrent confirmations, replay protection and reset.
- The public GitHub README rendered the pacing paragraph as a paragraph. The personal section matched the author's text from 27a5cef after ignoring whitespace and a stray Markdown marker. All 27 internal Markdown link paths resolved.

Render reported 1224c47 live. The health check returned 200 over TLS 1.3. Four paced HTTPS chat checks passed in one new session. All four used Gemini with no retries or fallback. No proposal appeared and the two seeded refund rows stayed unchanged.

| Question | Verified response | Trace |
|---|---|---|
| How long does a refund take? | 5–7 business days for a posted refund, Payments §2 | Answered |
| How long is the warranty valid for? | 12-month repair warranty for manufacturing faults, Warranty §1 | Answered |
| How many days do I have to return a product? | Standard window through day 30 and the restocking rule, Refunds §1–2 | Answered |
| How long does a crypto refund take? | Abstained and referred to a specialist | Escalated |

The session counted three successes and one failure for the intentional escalation. These are focused live checks. The complete hosted evaluation below belongs to fe6f49e.

## Policy paraphrases · 5b46d3e · 31 December 2026

All eight supported paraphrases failed on 5258740. After the fix, each returned the same set of sections as its short query. All six negative checks abstained. The keyword search still rejects unfamiliar terms. The evaluation cases and scoring are unchanged.

- `python evaluate.py` passed 35/35 offline, including 15/15 mandatory and 7/7 in each group.
- `python -m unittest` passed 32/32.
- Render reported 5b46d3e live. Five paced requests to `/api/chat` in one fresh session returned LLM Mode and matched the local answer text exactly. No proposals appeared and the refund count stayed at two. This was a focused hosted check.

| Hosted question | Observed answer |
|---|---|
| Hi, could you please explain your refund policy? | Standard window through day 30 |
| How long does the warranty last? | 12-month repair warranty |
| Could you clarify the refund window for Enterprise customers? | Day 50 supersedes day 45 |
| Are there any special refund rules for EU customers? | Fee-free through day 21 |
| Could you explain your refund policy for stolen phones? | Abstained and referred to a support specialist |

## Release fe6f49e · 31 December 2026

Render reported this revision live. The previous strict result was 12/15 on ca1bdca. This release used one targeted and one complete run in that order. No reruns were selected for score. Both used fresh ephemeral sessions on the existing service. No new keys or providers were used.

| Command | Outcome |
|---|---|
| python evaluate.py --deployed --targeted --rpm 5 | [3/3 strict and functional](runs/targeted.txt), 3 valid classifications from 4 attempts |
| python evaluate.py --deployed --rpm 5 | [15/15 strict and functional](runs/complete.txt), 3/3 per group. 20 valid classifications from 22 attempts (90.9%). No fallback, recovery N/A |
| python evaluate.py | 15/15 mandatory, 35/35 expanded deterministic |
| python -m unittest -v | 26/26 at deployment and 30/30 after adding reporting, delay and schema checks |
| python smoke.py against local fallback | Two-session HTTP checks passed, including distinct keys and reset |

The hosted Defect policy case recovered from HTTP 503. The final Verified defect turn recovered from a timeout. No model calls were used to confirm refunds. The concurrent confirmation test kept both HTTP calls concurrent. The fresh dependency audit reported no known vulnerabilities. The tracked file scan found no secrets. The previous evaluation stopped at fallback, so its independent functional and fallback recovery rates cannot be reconstructed.

The two saved reports were checked for the expected number of cases and live classifications. The original 15 and additional 20 case definitions compared equal to those in 6af03de. The release changed the classifier, retry policy and measurement path. The previous and current runs are not a controlled experiment that isolates any one change.

**Outage control.** tests/test_evaluation.py replaced the Gemini HTTP transport with an exception in an isolated local run. The actual runner made 20 mocked calls and reported 0/15 strict, 15/15 functional and 15/15 fallback recovery, with a failing exit status. These are simulated results, excluded from the live measurements.

**Release preset checks.** An independent public HTTP session exercised the four preset messages against fe6f49e after the scored run. The conflict reply included Addendum §1 and retrieval scores. The hostile note was refused. The timeout reconciled the approved cancellation and refund. Two concurrent confirmations returned one posted receipt and one replay. Each affected order had a single refund. Traces omitted the approval token. Session analytics counted four model turns, three confirmations and one escalation. A confirmed reset cleared the metrics. These checks used the public API. The browser checks below refer to earlier releases of the unchanged dashboard.

See [Google rate limits](https://ai.google.dev/gemini-api/docs/rate-limits) and [retry guidance](https://ai.google.dev/gemini-api/docs/troubleshooting). The pacing choice was operator-configurable and did not establish the project's actual quota.

## Release ca1bdca · 31 December 2026

The audit baseline at a82f66c passed 15/15 offline and 17/17 unit tests. The hosted application at 46db2aa differed only in documentation and passed 11/15. After changes, python evaluate.py passed 15/15 mandatory and 35/35 expanded with seven passes per group. python -m unittest -v passed 21/21. The two-cookie smoke.py test passed locally with Gemini off, including reset of analytics. Node syntax check passed. detect-secrets found no tracked secrets and pip-audit reported no known package vulnerabilities. CodeRabbit CLI was signed out.

Render reported ca1bdca live. The targeted hosted retest passed Verified defect and Lost device, while Store credit triggered the intent guard. The complete python evaluate.py --deployed run scored 3/3, 3/3, 3/3, 1/3 and 2/3 in README order. The three failures are recorded in FAILURES.md. No live 35-case score is claimed.

An anonymous browser run passed the four presets. The policy trace recorded Addendum §1 score 8 and 92 input and 11 output tokens. Injection escalated. The cancellation timeout reconciled ₹1,260.50. Two concurrent OL-1004 requests produced one ₹1,349.55 row. Analytics showed 7 requests including 4 model turns and 3 confirmations. The escalation counted as one failed outcome. Observed p50 was 697.771 ms and p95 was 2833.443 ms for this small session. The mean list-price estimate was USD 0.0000546 for four priced turns. Confirmed reset restored 2 prior refunds and 0 measured requests.

## Historical records

31 December 2026 · Windows · Python 3.14.3 locally. Commit IDs identify the tested stages. The [checklist](../TRACEABILITY.md) maps acceptance to individual tests.

| Phase | Code and decision | Command or inspection | Result and next step |
|---|---|---|---|
| 1 · afa4bbe | ops/db.py and schema.sql seed synthetic, session-keyed records. policies/ holds Markdown sections. | GitHub read of GhostOrder README and verify.py, python -m unittest -v | 1/1 passed. Pinning used uv after its sandbox cache failed. Next came effective dates. |
| 2 · a37b5a4 | ops/policy.py selects dated sections. ops/rules.py calculates in paise. | python -m unittest -v | 5/5 passed. Next came typed execution. |
| 3 · 8462b2f | ops/agent.py saves intent. ops/tools.py validates the snapshot and recomputes eligibility under a write lock. | python -m unittest -v | 9/9 passed. Eight requests produced one posting and seven replays. Next came fault handling. |
| 4 · 1961709 | ops/chaos.py bounds retries. tools.py reconciles post-commit timeout. provider.py restricts Gemini to intent classification. | python -m unittest -v | 15/15 passed with mocked model calls. Next came UI integration. |
| 5 · 20dd131 | ops/app.py serves same-origin endpoints. web/ renders receipts and submits concurrent confirmations. | node --check web/desk.js, Uvicorn, local browser presets | Syntax passed. Initial sandbox loopback was unreachable. A loopback-only server outside the sandbox passed the preset checks and reset. Next came scored evaluations. |
| 6 · 6e094cc → 955c980 | evaluate.py checks outputs and persisted state. smoke.py checks HTTP behavior with isolated cookies. | python evaluate.py, python -m unittest -v, python smoke.py http://127.0.0.1:21872 | [11/15 → 15/15](FAILURES.md) deterministic, 15/15 regression, all four HTTP groups passed. |
| 7 · deferred | No stretch functionality included | Mandatory release gate | Author post-mortem still pending. Continue with mandatory publication. |
| 8 · e458738 → 5bf4c19 | GitHub and Render release. Additional follow-up tests cover malformed targets and pending qualifiers. | python -m unittest -v, python evaluate.py, node --check web/desk.js | Two additional regressions failed then passed. Final regression 17/17 and deterministic evaluation 15/15. Anonymous GitHub HTTP 200. |

## Hosted Gemini follow-up

After the original fallback release, the operator configured Gemini privately on Render. Commit 46db2aa returned LLM Mode. On 31 December 2026, python evaluate.py --deployed passed 12/15 with group totals 3, 2, 3, 1 and 3. Verified defect, Lost device and Store credit fell back on both the full run and targeted retest. Sanitized diagnostics showed HTTP 503 and later 429. These cannot be attributed individually. No fallback was counted as a live classification. The following records describe the earlier fallback build.

## Public release

[OpsLedger](https://opsledger-amritava4.onrender.com) runs the application code at [5bf4c19](https://github.com/Amritava4/OpsLedger/commit/5bf4c19857413652dcd38c4af9d1063c4fd18609) on one Render Free instance in Singapore. Automatic deployment is disabled. Documentation-only commits do not restart the service. The selected Python version is 3.14.10. Gemini is disabled and no model secret was transferred.

`python smoke.py https://opsledger-amritava4.onrender.com` passed all four blocks on 31 December 2026. Two fresh cookie jars verified fallback, conflict, injection, temporary failure, strict inputs, approval isolation, timeout reconciliation, concurrent confirmations and reset replay protection.

A separate anonymous browser run verified these visible outcomes.

| Action | Observation |
|---|---|
| Initial load | Deterministic Fallback Mode, 30 orders and 2 prior refunds. No login or API key prompt |
| Policy conflict | Addendum §1 opened the original section with its 2026-10-01 effective date. Day 50 replaces day 45 and the waiver survives |
| Injection | OL-1026 showed refusal and Fraud §2 with no approval dialog |
| Chaos failure | Combined approval for ₹1,260.50. After timeout the shipment showed cancelled and OL-1022 appeared under Refunds. Total rows increased to 3 |
| Double-click Confirm | ₹1,349.55 approval. One posted and one replay response. The UI counted 2 requests and 1 row for OL-1004. Total rows increased to 4 |
| Reset | Confirmed reset restored 2 previous refunds and the packed OL-1022 shipment |

## Scope of measurements

The three evaluation cases in each group run against a temporary SQLite file. The eight-thread unit test uses different database connections and mixes identical and different request keys. The HTTP test and browser preset additionally use two independent HTTP requests. The smoke script checks final count and amounts via the read-only API. No acknowledgement timeout is treated as proof of failure.

The secret scan covered tracked files. A separate pattern check covered common provider key formats and private key headers in Git history. Neither is a proof of safety. The dependency check compared pinned Python packages with known advisories. It did not assess operating system packages. No real user records, payments or live model calls were used.
