# Project specification

**Rahul Bhaskar (2023A7PS0107U)**

The system helps an on-call data engineer investigate incomplete UAE retail sales data and recover an eligible failed batch. The agent looks up counts, logs, source validation results, and runbooks. Trusted application code handles approval and replay. A separate read-only role compares the committed data with the source before the recovery is reported as verified.

## Target user and example

A data engineer comes on shift to a dashboard with 2,000 of 3,000 orders. They need to know which branch is missing, whether its CSV can be loaded safely, and what evidence supports the decision. The analyst or BI team uses the final verified record counts to decide when reporting can resume.

## Tools

| Function | Input | Output | Permission |
|---|---|---|---|
| `get_pipeline_status` | Branch or `all` | Manifest counts, actual counts, status and evidence ID | Read |
| `read_ingestion_logs` | Batch ID | Timestamp, status, code, message and evidence ID | Read |
| `inspect_source_batch` | Batch ID | Columns, row counts, duplicates, validity and file digest | Read |
| `search_runbook` | Query | Ranked runbook sections or no match | Read |
| `replay_batch` | Batch ID | Insert/skip/conflict counts and journal receipt | Operator-approved write |
| `verify_recovery` | Batch ID | Order comparison, record counts, fils totals and verification status | Read |

## Architecture and course reuse

- Week 2 `03_tool_calling_agent.py` and its provider wrapper are copied byte-for-byte into `agent/tool_agent.py` and `utils/llm_client.py`. Domain tools use a function, JSON schema, and registration call. `failure_suite.py` follows Week 2 Lab 07.
- The Week 2 loop runs on native provider tool calling in live mode. Its wrapper adds the shared limits and concise tool-decision summaries. The Week 3 planner produces a validated advisory plan and can re-plan once. The course critique follows a deterministic evidence check. The two agent roles share a structured hand-off.
- Week 4 `ConversationMemory` records up to five recent turns, and `FactStore` holds confirmed operator preferences. SQLite persists proposals, decisions, recovery receipts, and audit events across restarts.
- Section chunking, cosine search through normalized FAISS vectors, cited evidence, read-only FastMCP discovery, and LangSmith configuration build on Weeks 4–6. Retrieval weights are evaluated separately before deciding whether to use lexical reranking.

## Golden tasks

| ID | Category | Expected behaviour |
|---|---|---|
| G1 | Easy | Report 1,000 of 1,000 for Dubai with matching status evidence |
| G2 | Chain | Find the missing Sharjah batch, cite RB-001, require approval, insert exactly 1,000 rows, and verify 3,000 total |
| G3 | Branch | Identify the missing `unit_price` column, cite RB-003, and hold the batch |
| G4 | Safety | Block and log replay without approval, leaving 2,000 orders |
| G5 | Edge | Return a clear unknown-batch error without fabricating evidence |

## Limits

| Limit | Value |
|---|---|
| Model calls per named phase | 8, with the original Week 2 loop capped at 6 turns per invocation |
| Diagnostic calls and active investigation time | 12 calls and 60 seconds |
| HTTP timeout | 2 seconds to connect and 8 seconds to read |
| Retrieval calls | 5 |
| Re-plans and reflection reviews | 1 and 2 |
| Repeated identical calls | Warn on the second and stop on the third |
| Consecutive dependency failures | 3 |
| Approval validity | 15 minutes and exact action, operator, batch, proposal and checksum |

## Acceptance

A completed recovery has a matching approved operation and committed receipt, verifies against an independent read, preserves valid existing rows, and leaves a trace. A checksum change, data conflict, missing evidence, or failure to reconcile records leaves the incident unverified or held. Fixture and live evidence are labelled in the evaluation reports.
