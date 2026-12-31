# OpsLedger interview guide

## Explain the new panels

Open Execution trace after a policy question. The retrieval score combines topic matches and word overlap. The addendum gets priority and the precedence section is included as context. A score is not a confidence probability. ops/trace.py records nested steps on a request-local ContextVar. Only explicitly selected fields are copied. Tool timings overlap, so use the outer request time for latency.

Open Session analytics after a confirmation. ops/metrics.py saves counts and durations against the session, checking its reset generation before insertion. Sort durations and take the nearest rank for each percentile. A small sample makes p95 sensitive to one slow call. A confirmation has no model cost estimate. Missing usage stays unavailable.

Practice explaining why a daily quota signal stops calls, why a transient 429 may retry within a deadline, and why a lost refund acknowledgement requires reconciliation instead. The provider owns retries. The evaluator spaces turns without replaying them.

## Explain the system in a minute

Walk through “Refund OL-1001”. The server resolves an order reference within a browser session. A read joins four tables. The rules see day 20, a Standard account and no verified defect. On 249,999 paise, the rounded 10% fee is 25,000 paise. The quote is 224,999 paise [Refunds §1, §2]. There is no write to the refund ledger until approval. The executor rechecks the exact offer under a SQLite write lock and reads back the committed result.

## Follow the request

| File | What to show |
|---|---|
| web/desk.js | The reply opens a native dialog. Confirm sends only IDs, a token, a request key and an explicit approval. The race preset uses Promise.allSettled, then counts returned ledger rows. |
| ops/app.py | The server creates a random HttpOnly cookie. It checks the request header and JSON format. A separate reset key protects the session reset. |
| ops/agent.py | A turn revokes older proposals. Missing IDs preserve an intent, and later turns can change it. A revision check rejects a superseded turn. |
| ops/provider.py and ops/retry.py | Classification returns a validated intent with at most two retries. The schema excludes refund unless the deterministic context permits it. The independent runtime guard remains active. |
| ops/policy.py | Keyword matching selects document sections, checks dates and ranks by word overlap. The final answer quotes the text with section references. This is retrieval with an extractive response. |
| ops/rules.py | The code reduces the order to blocked, refund or cancel+refund. Windows are inclusive and all money uses paise. |
| ops/tools.py | Lookup exposes a quarantine flag instead of raw notes. Execution checks the snapshot and offer, then verifies the receipt. |
| ops/schema.sql | Composite foreign keys prevent accidental joins across sessions. The primary key on refunds forbids a second refund on an order. |
| ops/chaos.py | Three total lookup attempts, separated by 50 and 100 ms on repeated failure. The timeout fault lives after commit in tools.py. |
| evaluate.py, smoke.py | One runner checks the orchestrator and SQL directly. The other exercises an actual HTTP service with independent cookie jars. |

## Questions worth practicing

**Why both uniqueness constraints?** A request key identifies one attempt. It could be replaced by another key. The order constraint still protects the business invariant. A previously posted approval reads the existing receipt.

**Why BEGIN IMMEDIATE?** The executor acquires write access before it reads the approval. A competing writer waits or times out. SQLite uniqueness protects the invariant even if another code path misses that check. Model calls and retry sleeps stay outside the transaction.

**What happens on an unknown result?** The OL-1022 fault loses the acknowledgement after commit. A fresh read must find both the cancelled shipment and matching refund. Missing or unreadable state requires manual review. A failed insert before commit rolls back the cancellation too. A real external carrier would need a durable operation log, provider reconciliation and separately authorized compensation.

**How do you prevent injected instructions?** Keep raw notes and approval tokens away from the model. Quarantine every nonempty note in this fixture set. Use strict schemas, parameterized queries and code-controlled policy gates. Keyword filtering alone cannot provide safety.

**How do you stop hallucinations?** The model can only classify. The FAQ returns stored sections and the decision templates cite named rules. Synchronization between policy prose and code still requires review and boundary tests.

**What would break at scale?** SQLite serializes writers, public sessions need stronger resource limits and Render storage can disappear. The fixed review clock, absence of real authentication and lack of an external escalation queue are deliberate demo limitations.

## Practice edits

1. Change the EU threshold from 21 to 22 in the policy and rules together. Add a day-23 test and update the EU evaluation.
2. Add a payment-method column to orders. Propagate it through the seed, lookup model and read-only view. Confirm that the snapshot test still rejects a changed record.
3. Make the first two lookup attempts fail. Check the two delays and ensure the third succeeds. Restore the original fixture before the demo.
4. Explain why giving the browser a field named amount would be risky. Add a negative HTTP test for a forged action and confirm a 422 response with unchanged refunds.
