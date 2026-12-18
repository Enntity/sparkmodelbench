# Sparkles M5 on DGX Spark

The quality grader stopped on payment-recovery in two consecutive runs of the same recipe. Both times, parsing the tool call arguments as JSON raised a JSONDecodeError at line 1, column 39 in RigMark Quality (tools.py, line 216). Neither run produced an official quality score. The leaderboard contains the second run, with its error intact.

Both runs used the portable protocol. Exact-token prefill and prompt NLL are unavailable. In all three measured staggered C4 rounds on both runs, at least one stream failed the completion check.

## Repeatability

Generation values are median tokens per second. C8 is aggregate throughput for eight simultaneous code requests.

| Run | Code | Prose | Structured | C8 | Decode checks | Two-hop retrieval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Initial | 63.72 | 58.83 | 93.31 | 142.19 | 15/15 | 24/24 |
| Published repeat | 63.00 | 58.87 | 93.22 | 179.42 | 15/15 | 24/24 |

## Individual task diagnostics

Six task receipts were saved before the error on the published run. The five tasks after payment-recovery were run separately using the same build, settings and grader. Each row below reports the artifact verdict from its own receipt. No cross-run quality total was assigned.

| Task | Source | Artifact | Conversation finished |
| --- | --- | --- | --- |
| go-transfer-ledger | Published repeat | Fail | No |
| go-worker-pool | Published repeat | Fail | No |
| node-idempotency | Published repeat | Pass | Yes |
| python-expiry | Published repeat | Pass | Yes |
| statement-redact | Published repeat | Fail | Yes |
| stock-transfer | Published repeat | Pass | Yes |
| payment-recovery | Published repeat | Grader stopped | Unknown |
| evidence-revisions | Separate diagnostic | Pass | Yes |
| long-context-retrieval | Separate diagnostic | Pass | Yes |
| multilingual-evidence | Separate diagnostic | Pass | Yes |
| security-boundary | Separate diagnostic | Pass | Yes |
| ticket-routing | Separate diagnostic | Pass | Yes |
