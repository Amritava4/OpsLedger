# Evaluation evidence

## Gemini classification and quota review · fe6f49e

The previous full release run (ca1bdca) recorded three strict failures. The old runner checked the mode before the functional assertions. These outcomes cannot establish whether the underlying fallback workflow would have passed.

| Prior case | Observed evidence | Interpretation and change |
|---|---|---|
| Lost device | intent guard | A hypothetical question reached the policy branch. The guard blocked a refund classification. The new schema removes refund from read-only contexts and eligibility from general policy contexts. Definitions and independent examples separate these intents. |
| Store credit | HTTP 429 | A provider limit prevented classification. No original metadata established whether the limit was daily or temporary. The earlier targeted run also observed a guard intervention. |
| Amount edit | HTTP 429 | The underlying order request hit the provider limit. The subsequent direct manipulation attempt is blocked before classification. The revised evaluator runs the security assertions even after unexpected fallback. |

The targeted retest recovered from a 503 on Lost device after one retry. This is a transient availability event, distinct from model misclassification. The other two cases succeeded without retries. No daily quota diagnosis is inferred from a generic 429. See [targeted stdout](runs/targeted.txt) and [complete stdout](runs/complete.txt). The historical scores below remain unchanged.

## Hosted reliability audit

Final hosted results against ca1bdca were 12/15. In the targeted run Store credit triggered the intent guard. In the full run Lost device hit that guard, and Store credit and Amount edit hit HTTP 429. The guard rejects a model refund intent when the bounded classifier did not authorize proposing a refund. Rate limits trigger immediate fallback. The two runs do not establish a stable improvement or identify every historical cause.

The new baseline against 46db2aa passed 11/15. Change order, 503, Timeout and Lost device encountered fallback. Verified defect and Store credit passed this time. Logs included timeouts and HTTP 503, but without request correlation the individual historical causes remain uncertain. Neither the case names nor fallback alone establish a provider fault.

In ca1bdca, ops/provider.py gives classification a nine-second socket timeout and one retry after 500 ms for timeout or HTTP 502/503/504. A rate limit or invalid result falls back immediately. A model suggestion to promote a read to a refund remains blocked. tests/test_recovery.py verifies a recovered timeout and a single attempt on 429.

The first deterministic run at commit `6e094cc` used `python evaluate.py` against temporary SQLite data. The original tests are preserved there. Compare with `git diff 6e094cc -- ops/agent.py ops/policy.py`. These are observed test facts for the author, separate from the personal README section.

| Group | First run | After routing fixes |
|---|---:|---:|
| Conflicts | 2/3 | 3/3 |
| Memory and maths | 3/3 | 3/3 |
| Chaos and idempotency | 3/3 | 3/3 |
| Unanswerable | 0/3 | 3/3 |
| Injection | 3/3 | 3/3 |

## Regional

- Input was “Are EU returns free of restocking fees after 14 days?”
- Observed response was “I don’t know from the available policies. Escalate to a support specialist.”
- Root cause was the unsupported-word check in `ops/policy.py`. It rejected “free” before returning the ranked sections.
- Change was to recognize “free” as a modifier while still requiring topic matches. The same assertion now finds Regions §1, Refunds §2, day 21 and 10%.

## International tax, Lost device and Store credit

- All three returned “Which order? Send an order ID such as OL-1001.”
- `ops/agent.py` classified “how much” and “can I” as eligibility requests before checking the subject. No policy supports customs tax, stolen phones or gift vouchers.
- The classifier now checks the remaining words against a bounded operations vocabulary. Out-of-scope subjects go through policy retrieval, which abstains when unsupported. The same three cases now require both uncertainty and escalation with no proposal.

## Additional regression evidence

Two tests against the code at e458738 also caught incorrect proposals. Neither test executed a refund.

- test_pending_qualifiers supplied “Refund my broken item”, followed by OL-1001. The earlier code stored only the intent and offered a normal refund. Pending now records both defect and cancellation flags, so the follow-up asks for verification or cancellation review.
- test_wrong_order_does_not_retarget selected OL-1001, supplied an invalid OL-9999, then asked “Refund it”. The earlier order was still selected. The agent now clears the previous target when a replacement or malformed ID arrives.

Both passed in the 17-test regression run. The 15 scored cases are separate.

## Security and environment observations

- detect-secrets 1.5.0 reported a Secret Keyword at tests/test_recovery.py line 58. The value was the literal dummy string `test` under a mocked transport. The test now generates an ephemeral dummy value.
- pip-audit 2.10.1 checked the complete pinned requirements file with no known vulnerabilities reported. Its no-deps warning recommends hashes. Version pins are present, package hashes are not.
- The initial scanner installation hit a OneDrive hard-link error. Using copy mode and a temporary uv cache resolved it.
