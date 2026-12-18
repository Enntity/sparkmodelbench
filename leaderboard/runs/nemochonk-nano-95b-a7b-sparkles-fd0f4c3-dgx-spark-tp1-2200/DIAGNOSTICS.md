# Sparkles M5 at 2,200 MHz

RigMark Quality stopped on payment-recovery while parsing tool arguments as JSON. The error occurred at line 1, column 39 of the arguments in all three attempts, including the two [uncapped runs](../nemochonk-nano-95b-a7b-sparkles-fd0f4c3-dgx-spark-tp1/DIAGNOSTICS.md). The [primary receipt](result.json) retains the grader error. No official quality score was produced.

The first six rows come from the house run. The last five tasks ran separately after a fresh server start on the same unit with the same binary, checkpoint, GPU ceiling and grading limits. No cross-run totals are used.

| Task | Source | Artifact | Conversation finished |
| --- | --- | --- | --- |
| python-expiry | House run | Pass | Yes |
| node-idempotency | House run | Pass | No |
| go-worker-pool | House run | Fail | No |
| go-transfer-ledger | House run | Fail | No |
| statement-redact | House run | Fail | No |
| stock-transfer | House run | Pass | Yes |
| payment-recovery | House run | Grader stopped | Unknown |
| ticket-routing | Separate diagnostic | Pass | Yes |
| evidence-revisions | Separate diagnostic | Pass | Yes |
| multilingual-evidence | Separate diagnostic | Pass | Yes |
| long-context-retrieval | Separate diagnostic | Pass | Yes |
| security-boundary | Separate diagnostic | Pass | Yes |
