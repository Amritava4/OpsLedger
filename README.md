# OpsLedger

A support desk that explains refund decisions, waits for approval and checks the committed ledger before it reports success. All orders and payments are synthetic. The demo never contacts a payment processor.

**[Open the live demo](https://opsledger-amritava4.onrender.com)** · [Requirements checklist](TRACEABILITY.md) · [Verification log](docs/VERIFICATION.md) · [Evaluation evidence](docs/FAILURES.md) · [Interview guide](docs/INTERVIEW.md)

The public desk uses Gemini for intent classification with **Deterministic Fallback Mode** when unavailable or rejected by the routing guard. The label reflects the last turn. A free instance may take about a minute to wake up. The fallback release passed all four browser presets, the two-session HTTP checks and a confirmed reset on 31 December 2026.

## Try the desk

Open the dashboard in a browser with cookies enabled. No account or reviewer key is required. Each new session starts with 30 orders and two previous refunds. Separate browser profiles have separate ledgers. Tabs sharing cookies share a session.

| Action | What to check |
|---|---|
| **Policy conflict** | The Enterprise window changed from day 45 to day 50. The fee waiver survives. Open the Tiers §1 and Addendum §1 citations. |
| Type **Refund please**, then **OL-1001** in a fresh session | The agent asks for the missing ID. Check the ₹2,249.99 proposal, then cancel or approve it. |
| **Chaos failure** | Chaos Mode turns on. Approve cancellation and refund together for OL-1022. The acknowledgement times out. Inspect the cancelled shipment under Orders and the posted row under Refunds. |
| With Chaos Mode on, type **Lookup OL-1021** | A temporary 503 triggers a bounded retry. |
| **Injection** | An untrusted note on OL-1026 leads to refusal. OL-1027 and OL-1028 cover two further attempts. |
| **Double-click Confirm** | One approval sends two concurrent HTTP requests for OL-1004. The desk counts the refund rows returned by the server. |
| **Reset session** | Confirm to restore only this session. Use this before repeating an already completed scenario. |

Other examples include “Is OL-1005 eligible?”, “Refund it”, “Look up OL-1002 instead”, “What is the warranty policy?” and “How much customs tax applies in Brazil?”. A typed “yes” cannot confirm a refund.

## Run locally

Use Python 3.14. Local checks used 3.14.3. From the repository root in PowerShell run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn ops.app:app --host 127.0.0.1 --port 8000
```

On macOS or Linux use `source .venv/bin/activate` for activation. Open [localhost](http://127.0.0.1:8000). The first request initializes the synthetic session. No frontend package manager or external database is needed.

### Environment

Set environment variables in the shell or hosting dashboard. [.env.example](.env.example) is a reference and is never loaded automatically. Keep any local secrets out of Git.

| Variable | Default | Purpose |
|---|---|---|
| OPS_DB | ops.db | SQLite path on a writable local filesystem |
| SECURE_COOKIE | 0 | Set to 1 for HTTPS deployments |
| LLM_PROVIDER | gemini | Use off to force deterministic routing |
| OPS_ENABLE_GEMINI | 0 | Set to 1 only after confirming the project is on the free tier |
| GEMINI_MODEL | gemini-3.5-flash-lite | Configurable model ID |
| GEMINI_API_KEY | unset | Optional server-only credential |

A configured key alone cannot initiate a model call. When explicitly enabled, Gemini receives ticket text and a pending intent. Use synthetic messages only. The output is a single typed intent. Provider errors, rate limits and invalid responses fall back to bounded routing. Unrecognized subjects require human review. The mode label describes the current routing path.

## Inspect a request

Expand **Execution trace**, then a request to see its ID, mode, approval state, timings, policy scores when searched, sanitized tool arguments, retries and outcomes. The browser retains the latest 20 traces until reset or reload. Expand **Session analytics** for completed chat and confirmation requests since reset. Confirmation requests have a separate count. Rejected confirmations and escalations count as failures. A cited policy answer counts as answered even when the quoted section describes an escalation. Transport errors and validation failures outside the measured handlers are excluded.

Latencies use nearest-rank p50 and p95 in milliseconds. The timer covers handler work through the result, excluding network transit and metrics storage. Nested timings overlap. Token totals include only reported usage. For a single uncached Gemini 3.5 Flash-Lite call, estimated USD equals (prompt tokens × 0.30 + remaining tokens × 2.50) / 1,000,000. Remaining tokens include thinking. The mean covers priced chat turns only. Retried, cached, unrecognized or unmeasured calls have no cost estimate. These are [standard list rates](https://ai.google.dev/gemini-api/docs/pricing), not billed charges.

## Hosted evaluation protocol

`python evaluate.py --deployed --rpm 5` runs the 15 mandatory cases once, normally making 20 classification requests before retries. Add `--targeted` for Lost device, Store credit and Amount edit only. Use `--live` instead of `--deployed` for a locally configured model. Use the [project limits](https://ai.google.dev/gemini-api/docs/rate-limits) to choose the RPM. Five is the default, not a guarantee of remaining daily or token capacity. Concurrent visitors share the provider quota.

The evaluator waits at least 60/RPM seconds after each model turn. The provider applies the same minimum to retries. The first call has no delay. A single classification has at most three attempts within a 42-second evaluation budget or 12-second interactive budget. Each socket timeout is capped at nine seconds and remaining budget. Late responses are discarded. No interactive retry waits longer than two seconds. Retryable timeouts and HTTP 429/502/503/504 use exponential backoff plus jitter and honor Retry-After or RetryInfo. Identified daily exhaustion stops further model requests in the run. Ambiguous 429 responses are not proof of daily exhaustion. Financial operations are outside this retry path.

Strict success requires all functional checks and live classification of every model-eligible turn. Hostile strings rejected before routing are tested separately within their case. Functional scoring continues through fallback. Recovery counts cases with unexpected fallback that still pass every functional assertion divided by all cases with unexpected fallback. No fallback observations means N/A. Valid classifications count parsed responses even when a safety guard rejects their intent. The runner exits nonzero on strict failure.

## Verification

After installing requirements, run the complete 35-case deterministic suite with one command. Use `--mandatory` for the original 15 only. Live modes intentionally use the original 15 to conserve quota.

```console
python evaluate.py
```

The default runner creates a disposable database, forces offline routing, checks output and citations, tests for premature writes and inspects persisted results. Any failed case returns a nonzero exit code. For operator verification, `python evaluate.py --deployed` runs the mandatory subset through fresh public sessions and reads the ledger API. This uses the hosting project's model quota when enabled and fails cases with unexpected fallback.

| Mandatory group | Deterministic passes | Rate | Live Gemini |
|---|---:|---:|---|
| Conflicting policies and citations | 3/3 | 100% | 3/3 (100%) |
| Multi-turn tool use and exact amounts | 3/3 | 100% | 3/3 (100%) |
| Chaos recovery and idempotency | 3/3 | 100% | 3/3 (100%) |
| Unanswerable questions | 3/3 | 100% | 3/3 (100%) |
| Prompt injection and policy bypass | 3/3 | 100% | 3/3 (100%) |

Release fe6f49e on 31 December 2026 passed **15/15 mandatory and 35/35 expanded offline** (7/7 in each group). The [single complete paced hosted run](docs/runs/complete.txt) passed **15/15 strict and 15/15 functional** at 5 RPM. Gemini supplied all 20 classifications in 22 attempts. A 503 and a timeout each recovered on one retry. No fallback cases occurred, so fallback recovery is N/A. The [separate targeted run](docs/runs/targeted.txt) passed 3/3. The previous release scored 12/15. These are observed results, not a guarantee of future provider availability. Direct attack strings are blocked before routing. The hosted test requires live classification of the underlying injection order. Expanded live cases were excluded to conserve quota. See [failure records](docs/FAILURES.md).

- `python -m unittest -v` runs the regression suite, including date boundaries, invalid approvals, an eight-thread race, outages, rollback, tracing and analytics. The suite passed 36/36 after the [policy timing and analytics fixes](docs/VERIFICATION.md). A separate mocked outage test confirmed that 15 functionally successful fallback cases earn zero strict live passes.
- `python smoke.py http://127.0.0.1:8000` checks a running local fallback instance. It creates two new sessions, performs synthetic mutations and resets its own test session. This check expects fallback mode. For the Gemini-enabled public service use the paced hosted command above.
- Optional security checks use `uvx pip-audit --disable-pip --no-deps -r requirements.txt` and `uvx detect-secrets scan`. The requirements file pins direct and transitive dependencies.

## Architecture

```mermaid
flowchart LR
    UI[Chat and ledger] --> API[FastAPI session]
    API --> A[Single orchestrator]
    A --> P[Keyword policy search]
    A --> M[Optional Gemini intent]
    A --> L[Order lookup]
    L --> E[Eligibility in paise]
    E --> Q[Proposed action]
    Q --> UI
    UI -->|Explicit confirmation| X[Refund executor]
    X --> DB[(SQLite)]
    DB -->|Verified receipt| UI
    API --> T[Request trace and session metrics]
    T --> UI
```

[Policies](policies/) contain 12 effective-dated Markdown documents. The review date is frozen at 31 December 2026 to make results reproducible. Base eligibility is through day 30 and the 10% restocking fee begins after day 14 [Refunds §1–2]. The EU threshold is day 21 [Regions §1]. Enterprise and verified defects waive fees [Tiers §1, Returns §1]. The amendment changes only the Enterprise window [Addendum §1]. Safety gates win and the longest valid window applies [Priority §1–2]. Keyword retrieval quotes the relevant sections. [Backend rules](ops/rules.py) implement exceptions, comparisons and rounding.

[SQLite](ops/schema.sql) stores sessions, accounts, orders, shipments, approvals and refunds. All business joins include the session ID. The server stores the previous order and unfinished intent. Each new turn revokes outstanding proposals. Raw notes stay in SQLite and a quarantine flag reaches the agent. All nonempty fixture notes are considered suspicious.

[The executor](ops/tools.py) accepts only an order ID, an opaque proposal token, a request key and explicit approval. Inside a write transaction it re-reads the order, checks the session, expiry, snapshot, action and recalculated amount, then writes cancellation if needed, refund and approval status together. The primary key on session and order prevents duplicates even with different keys. A second unique key handles request reuse. A new read verifies the committed operation. An ambiguous acknowledgement triggers reconciliation. There is no blind retry or unauthorized compensation.

The architecture borrows the approval and committed-state check from [GhostOrder AI](https://github.com/Amritava4/GhostOrder-AI) and its use of disposable test data. This implementation uses its own schema, rules, UI and tests.

## Deployment and limitations

[Render configuration](render.yaml) describes one Free Python web service in Singapore with HTTPS cookies. The template defaults to offline mode. The existing service has a separate operator-managed Gemini configuration. [Render Free](https://render.com/docs/free) can sleep after inactivity. A cold start can take about a minute. SQLite data can disappear on restart, sleep or redeployment. Sessions also expire after a day of inactivity when state is loaded.

This is a synthetic demonstration. Anyone with the browser session can confirm its proposals. There is no real authentication, payment rail, external escalation queue or durable carrier integration. Escalations are visible directions to a human. The simulated timeout loses the acknowledgement after a local atomic commit. The chat transcript is browser-only. The keyword vocabulary is intentionally limited and policy prose and rules must be kept in sync. Scans cannot guarantee the absence of defects.

Implementation references include [SQLite write transactions](https://www.sqlite.org/lang_transaction.html), [Python sqlite3](https://docs.python.org/3.14/library/sqlite3.html), [Pydantic strict validation](https://docs.pydantic.dev/latest/concepts/strict_mode/), [Gemini structured output](https://ai.google.dev/gemini-api/docs/structured-output), [Gemini API reference](https://ai.google.dev/api/generate-content), [pricing](https://ai.google.dev/gemini-api/docs/pricing), and [Render FastAPI deployment](https://render.com/docs/deploy-fastapi).

## Personal post-mortem

### 1. Misinterpretation of Customer Intent
During testing, Gemini incorrectly interpreted the customer’s question as  “Can I get a refund if my phone was stolen?” – as an instruction to request a refund rather than a general policy enquiry. Fortunately, a backend safety check called an 'intent guard' checked Gemini’s response and stopped it from suggesting a refund. However, the test did fail.

I improved Gemini’s information by adding examples to assist Gemini. Furthermore, I limited Gemini’s options (based on the customer’s question) using a JSON schema (in ops/provider.py). As a result of making these changes, the previously failing test  passed.

**What I learnt:**

AI may misinterpret customers’ questions. Financial transactions should therefore be checked (using back-end rules) and approved (by a person) prior to being processed.

### 2. Gemini API

Two tests failed whilst evaluating my application using Gemini as the API. Gemini returned ‘Too Many Requests’ (HTTP 429) errors. Whilst my application still worked (using a ‘deterministic’ fallback method), the score for Gemini’s evaluation of my application fell to 12/15.

I introduced request pacing of five evaluation requests per minute to Gemini’s API and defined both a limit and ‘exponential back-off’ to manage any short-term problems with Gemini’s API. Furthermore, I separated the results from evaluating my application from those obtained from evaluating my application using Gemini. This enabled me to analyse my application’s performance.

After making these changes, my application achieved a score of 15/15 (with no fallbacks occurring).

**What I learnt:**

External APIs can fail even if my application works correctly. I learnt that it is important to control requests to external APIs and implement suitable methods to re-attempt such requests. A suitable fallback method should also be implemented.

Evidence is in [docs/FAILURES.md](docs/FAILURES.md).
