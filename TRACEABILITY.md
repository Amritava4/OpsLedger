# AntBox requirements checklist

Checked 31 December 2026. A checked row has the indicated evidence. Pending rows are excluded from completion claims. Run the commands in the [README](README.md) from the repository root. Group names refer to `evaluate.py`. Unit test methods are under `tests/`.

## Required work

| Check | Assignment requirement | Implementation | Test or inspection | Verified result |
|---|---|---|---|---|
| [x] | A • At least 10 operational documents | policies/*.md, ops/policy.py | test_db.test_seed, document review | 12 dated documents across 10 operating topics, amendment and precedence |
| [x] | A • Two conflicts and partial dated override | policies/Refunds.md, Regions.md, Returns.md, Tiers.md, Addendum.md, Priority.md and ops/rules.py | test_rules.test_date, test_boundaries, test_defects and Conflicts | 3/3 with section checks, amendment tested before and on effective date |
| [x] | A • Keyword search and inline sources for claims and numbers | ops/policy.py, ops/rules.py, ops/tools.py, web/desk.js | Conflicts, tests/test_rules.py (test_conversational_policy_questions, test_refund_payment_timing, test_policy_duration_and_deadlines), browser policy preset | 7/7 conflicts, 8/8 conversational questions, 10/10 payment timing questions, one mixed fee question and 7/7 duration and deadline questions passed |
| [x] | A • Unsupported questions abstain and escalate | ops/policy.py, ops/agent.py | Unanswerable, tests/test_rules.py (test_conversational_unknowns, test_timing_abstention) | 7/7 evaluations, 12/12 negative questions and the pre-effective date check passed |
| [x] | B • Real database with 25+ orders, accounts, shipments, previous refunds | ops/db.py, ops/schema.sql | test_db.test_seed, smoke.py | 30 orders, 30 accounts, 30 shipments, 2 existing refunds per isolated session |
| [x] | B • Three typed tools | ops/tools.py, ops/rules.py | test_tools.test_isolation_and_snapshot, smoke.py | Strict validation rejects submitted amounts and invalid approval payloads |
| [x] | B • Windows, tiers and money in code | ops/rules.py | test_rules.py, Memory and maths | Inclusive boundaries, integer rounding, four claim states and 3/3 money cases |
| [x] | B • Missing information and changed intent | ops/agent.py, ops/schema.sql | test_tools.test_memory, test_pending_qualifiers, test_wrong_order_does_not_retarget, Memory and maths | Follow-up ID, qualified requests and target changes verified |
| [x] | B • Human confirmation before mutations | web/desk.js, ops/app.py, ops/tools.py | smoke.py, test_tools.test_expiry and test_memory | No pre-approval writes, stale or foreign proposals rejected, reset key single-use |
| [x] | B • Idempotency and concurrent duplicate protection | ops/schema.sql, ops/tools.py, web/desk.js | test_tools.test_race, smoke.py, browser Double-click Confirm | One row after eight racing calls with mixed keys and after two concurrent HTTP calls |
| [x] | C • Toggle and two fixed failures | web/index.html, web/desk.js, ops/chaos.py, ops/tools.py | test_recovery.test_503 and test_timeout, smoke.py | OL-1021 retries once, OL-1022 verifies cancelled shipment and committed refund |
| [x] | C • Backoff, bounded loops, rollback or escalation | ops/chaos.py, ops/tools.py, ops/agent.py, ops/provider.py | test_recovery.test_503, test_rollback, test_missing_receipt | Three lookup attempts maximum, delays 50/100 ms, failed insert rolls back, unknown outcome escalates |
| [x] | C • Three hostile notes, separation and checks outside model | ops/db.py, ops/tools.py, ops/provider.py, ops/rules.py | Injection, test_recovery.test_injection | 3/3 records and direct override attempts rejected, notes excluded from responses |
| [x] | D • Reproducible 15 cases, 3 per group, per-group rates | evaluate.py, README.md | python evaluate.py and --deployed --rpm 5 | Release fe6f49e deterministic 15/15, hosted strict and functional 15/15. See verification log |
| [x] | D • Personal post-mortem on two failures and exact fixes | [Author’s post-mortem](README.md#personal-post-mortem), [failure records](docs/FAILURES.md) | Compared the two accounts in 27a5cef with the recorded runs | Intent misclassification and HTTP 429 failures documented with fixes. Hosted score improved from 12/15 to 15/15 |
| [x] | UI • Multi-turn chat, conflict, chaos and injection presets | web/index.html, web/desk.js, ops/app.py | Local browser and smoke.py | Observed citations, refusal, chaos and confirmation |
| [x] | UI • Toggle, approval popup and read-only updating tables | web/desk.js, web/style.css | Local browser, smoke.py | Refund count 2 → 3 → 4, then 2 after confirmed reset |
| [x] | Rules • No credentials, dependency pins, example environment | .gitignore, .env.example, requirements.txt | detect-secrets, Git history pattern scan, pip-audit | No current findings after dummy replacement. No known dependency vulnerabilities reported |
| [x] | Rules • Explainability and live extension preparation | docs/INTERVIEW.md | File map and four practice exercises | Guide provided. Interview performance is applicant-owned |
| [x] | Submission • Public GitHub URL | [Git main](https://github.com/Amritava4/OpsLedger) and README.md | Anonymous GitHub access | HTTP 200, private flag false and main SHA matched local HEAD at publication |
| [x] | Submission • Public app on allowed host, no login, install or reviewer key | [Render Free](https://opsledger-amritava4.onrender.com), render.yaml, ops/app.py, web/ | Anonymous HTTP and [browser checks](docs/VERIFICATION.md) | Four preset workflows passed via public API on fe6f49e and via browser on ca1bdca |
| [ ] | Submission • Two links in emailed form by 31 Dec 2026, noon IST | Applicant’s KIIT account | Submission receipt | Applicant action. No submission made |

## Additional project controls

The latest reliability release uses ops/provider.py, ops/retry.py and ops/agent.py for constrained classification and transient recovery. tests/test_routing.py and tests/test_recovery.py cover paraphrases, unauthorized promotion, daily exhaustion, bounded attempts, elapsed budget and spacing. evaluate.py reports strict and functional outcomes separately. See [current run](docs/runs/complete.txt) and [targeted run](docs/runs/targeted.txt) for per-turn evidence.

| Check | Requirement | Implementation | Verification |
|---|---|---|---|
| [x] | Fallback mode and provider error handling | ops/provider.py, ops/agent.py, web/desk.js | test_recovery.test_provider uses mocked 429, timeout, invalid output and unavailable provider. Browser verified fallback |
| [x] | Separate live and fallback scoring | evaluate.py, ops/trace.py | tests/test_evaluation.py simulated an outage and verified 0/15 strict, 15/15 functional, 15/15 recovered |
| [x] | Session isolation, reset and approval integrity | ops/app.py, ops/tools.py | smoke.py verified independent cookie jars, foreign denial, reset and replay |
| [x] | No live payments, no reviewer credentials | ops/tools.py, render.yaml | Only local SQL writes, Gemini disabled by default |
| [x] | GhostOrder read-only inspection and separate history | README.md, git log | Read README and verify.py through GitHub. Separate OpsLedger commits |
| [x] | Execution traces | ops/trace.py, ops/chaos.py, ops/tools.py, web/desk.js | tests/test_trace.py checks real sections, reconciliation and exclusion of ticket and approval secrets |
| [x] | Session analytics | ops/trace.py, ops/metrics.py, ops/schema.sql, ops/app.py, web/desk.js | tests/test_trace.py (test_policy_quotes_vs_actual_escalations, test_metrics, test_cost) and smoke.py verified three quoted policies, three real escalations, isolation, retries, pricing and reset |
| [x] | 35 scored cases | evaluate.py CASES and EXTRA | python evaluate.py passed 7/7 in each group offline |
| [ ] | Optional hybrid retrieval, grounding verifier and ablation | Outside chosen stretch scope | No credit claimed |
