# Session 20 capability map and Appendix B checklist

The score is 0 for absent, 1 for partial or weak and 2 for working with reproducible evidence.

| Capability | Score | Evidence |
|---|---:|---|
| Loop and reasoning | 2 | Week 2 loop, checked Week 3 plans, structured citations, bounded critique and live tool choices. [Live demo proof](live_demo.json) |
| Tools | 2 | Six tools, real CSV and SQLite, loopback HTTP validation, and 24 failure-suite probes. [Failure suite](tool_failures.json) |
| Memory and state | 2 | Confirmed preference with expiry and forgetting, durable incidents and receipts, zero inserts after restart. [Run proof](run_proof.txt) · [Regression results](../../evals/results/regression.json) |
| RAG | 2 | Five local runbooks, saved FAISS index, observed citations, explicit no-match, ten queries at three weights. [Retrieval results](../../evals/results/retrieval.json) |
| Roles and hand-offs | 2 | Investigation and read-only verification, with a trusted deterministic executor between them. [Hand-off and trace](local_trace.json) |
| MCP | 2 | FastMCP stdio discovery and two read-only calls run against real synthetic metadata. [Discovery and calls](mcp_discovery.json) |
| Tracing | 2 | Local structured events and a verified hosted LangSmith run capture the live investigation. [Trace link](trace_link.txt) |
| Golden tasks | 2 | The five course cases are asserted against underlying database state. [Task scores](golden.txt) |

## Two repairs with observed results

| Repair | Before | After | Reproduce |
|---|---|---|---|
| Bind reset to the synthetic database | A demo reset replaced the manifest in an unlabelled SQLite fixture. | The application identifier check refused the operation and preserved the original file digest. | `python -m evals.record_evidence --mcp`, or `python -m pytest -q -k reset_rejects`. [Before](reset_before.txt) · [After](reset_after.txt) |
| Handle invalid model tool requests | Groq rejected a tool call without the required `batch_id`. The run stopped at 2,000 orders. | A regression fixture recovered after one rejected tool request. A separate live run using the updated adapter and GPT-OSS-20B verified the recovery. | `python -m pytest -q -k provider_`, then use the live command in the README. [Before](provider_before.txt) · [After](provider_after.txt) |

The live runs differed in model and adapter configuration. The retry regression isolates the effect of the one-retry guard.

## Other Appendix B items

- [Project pitch, tools and golden tasks](../../PROJECT_SPEC.md)
- [Three runtime skills](skills.md) and [skill checks](skills_test.txt)
- [Input, approval, output and limit controls](guards.md)
- [Standards cards](../s21/standards_cards.md), [data governance map](../s21/governance_map.md) and [denied replay](../s21/gate_proof.txt)
- [Seven-minute outline, architecture diagram, risks and 90-second fallback script](../../PRESENTATION.md)

For the presentation, record the fallback video and rehearse the timed screen share.
