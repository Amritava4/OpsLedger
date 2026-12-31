# AntBox acceptance checklist

| Requirement | Implementation | Verification | Status |
|---|---|---|---|
| A • 10 documents and dated exceptions | policies/*.md | tests/test_db.py, policy suite pending | In progress |
| B • SQLite orders, accounts, shipments and refunds | ops/db.py, ops/schema.sql | tests/test_db.py | Pending |
| A • retrieval, citations, abstention | Phase 2 | policy tests | Pending |
| B • tools, memory, approval, idempotency | Phase 3 | transaction tests | Pending |
| C • failure recovery and injection defense | Phase 4 | fault tests | Pending |
| UI • single screen, presets and tables | Phase 5 | browser | Pending |
| D • grouped evaluation and failure records | Phase 6 | evals | Pending |
| Public links and author post-mortem | Phase 8 | anonymous access, author review | Pending |
