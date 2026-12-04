# Agentic Data Pipeline Recovery System

**Rahul Bhaskar (2023A7PS0107U)** · BITS Pilani Dubai Campus

A local operations dashboard for investigating missing or malformed retail sales batches. It helps an on-call data engineer work out what failed, decide whether a replay is safe, and verify the result. The demo uses synthetic orders from Dubai, Abu Dhabi, and Sharjah.

In the main scenario, Dubai and Abu Dhabi each load 1,000 orders. Sharjah's importer times out before its database transaction, leaving the report at **2,000 of 3,000 orders**. A live Groq run identified the batch and cited the recovery procedure. After operator approval, the application restored 1,000 orders, reconciled them with the source, and inserted zero rows on retry.

[Problem statement](PROBLEM.md) · [Project specification](PROJECT_SPEC.md) · [Presentation and fallback script](PRESENTATION.md) · [Appendix B checklist](evidence/s20/capability_map.md)

## Architecture

```mermaid
flowchart LR
    UI[Streamlit dashboard] --> I[Investigation agent]
    I <-->|Native tool calls| M[Groq model]
    I --> D[Read-only diagnostics]
    D --> S[CSV files, manifest and SQLite]
    I --> K[Runbooks and FAISS index]
    I --> P[Verified recovery proposal]
    P --> H[Operator approval gate]
    H -->|Approved proposal| R[Deterministic replay executor]
    R -->|Orders and receipt in one transaction| S
    R -->|Structured hand-off| V[Verification agent]
    V -->|Read source, rows and receipt| S
    I --> A[Local events and audit]
    R --> A
    V --> A
    I -.-> L[Optional LangSmith trace]
```

### Agents and permissions

| Component | Responsibility | Permissions |
|---|---|---|
| **Investigation agent** | Uses the course `ToolAgent` and `LLMClient` to select diagnostic tools, explain the failure using their results, and propose a replay when the evidence supports it. | Reads pipeline data and runbooks. The application records the proposal. |
| **Operator and approval gate** | The operator reviews the affected batch, evidence and expected impact in Streamlit. The application checks the approval against the proposal, operator, batch, action and source checksum. | The operator can approve, reject or revise a proposal. A revised proposal needs its own approval. |
| **Recovery executor** | Calls `replay_batch`, applies the approval checks and writes the missing orders and receipt in one SQLite transaction. | The trusted Python application owns this write. The tool is absent from the model's tool list. |
| **Verification agent** | Receives the hand-off, re-reads the source and reporting database, and checks the committed recovery receipt. Returns `verified` or `unverified`. | Read-only. It runs deterministic Python checks. |

The hand-off carries the incident ID, operator goal, batch ID, root cause, evidence IDs, runbook citations, approval status, execution result and remaining uncertainties. The [local trace](evidence/s20/local_trace.json) shows the hand-off and calls from both roles.

### How the investigation runs

1. **Check the request.** Validate length and scope, block requests that match known instruction or secret patterns, and load an advisory skill for a missing batch, duplicate records, or schema mismatch.
2. **Plan and act.** Variant A uses ReAct-style tool calling. B adds a validated plan for complex goals. C adds reflection. Plans can suggest up to six steps from the tool allow-list. The model selects which call to make next from the plan and current observations. If a planned tool call fails and usable evidence is missing, the agent can re-plan once.
3. **Verify the draft.** The model returns a structured outcome and cites observed evidence IDs. Python checks that those IDs exist and support the conclusion. Variant C also sends the draft and observations to a model reviewer for up to two rounds. Unsupported outcomes remain unverified, and the application does not create a replay proposal from them.
4. **Enforce limits.** The investigation has a 60-second active budget, up to eight model calls per named phase, up to 12 diagnostic calls and five retrieval calls. Its repeat guard warns on the second identical call and stops the third. The [project spec](PROJECT_SPEC.md) lists the full limits and timeout settings.

### Data, retrieval and transport

- **Data and state.** The application generates three CSVs of 1,000 orders and a batch manifest. SQLite stores orders, proposals, audit entries and recovery receipts. Money is stored in integer fils. Session memory keeps five recent turns. Confirmed report preferences are stored separately by operator, expire and can be deleted.
- **Runbooks.** The knowledge base contains five Markdown runbooks. The semantic retriever embeds sections with Sentence Transformers, searches a saved FAISS index by cosine similarity and returns up to three distinct runbooks with section IDs. Unrelated queries can return `no_match`, so the agent can abstain when the corpus has no supporting procedure.
- **Tool transport.** Pipeline status and ingestion logs are available as local Python calls, through the loopback HTTP service, or through FastMCP over stdio. The MCP client discovers the two tool schemas and validates returned results. Source inspection, retrieval, replay and verification run in the application process.
- **Evidence.** SQLite records decisions and recovery receipts. Local traces capture tool arguments, observations, timing and stop reasons. LangSmith captures the opt-in hosted investigation trace. [Hosted trace and model details](evidence/s20/trace_link.txt)

## Tool calls in the live demo

The saved 4 December run used Groq's `openai/gpt-oss-20b` model with variant C. The investigation used seven model calls, including planning, tool selection, a final draft and review. This table shows the actual diagnostic calls in order, followed by the approved recovery and verification.

| Step | Called by | Tool and inputs | Observed result |
|---:|---|---|---|
| 1 | Investigation agent | `get_pipeline_status(branch_id="Sharjah")` | 0 of 1,000 expected orders. Evidence `STATUS:SHJ-20261201`. |
| 2 | Investigation agent | `inspect_source_batch(batch_id="SHJ-20261201")` | The CSV contains 1,000 rows, the required columns and a source checksum. Evidence `SOURCE:SHJ-20261201`. |
| 3 | Investigation agent | `read_ingestion_logs(batch_id="SHJ-20261201")` | `LOAD_TIMEOUT` before the write transaction. Evidence `LOG:SHJ-20261201`. |
| 4 | Investigation agent | `search_runbook(query="LOAD_TIMEOUT Sharjah batch ingestion")` | Retrieved `RB-001:Preconditions`, which supports replay of an eligible missing batch. |
| 5 | Recovery executor after approval | `replay_batch(batch_id="SHJ-20261201")` | Inserted 1,000 orders and committed the recovery receipt. The pipeline reached 3,000 orders. |
| 6 | Verification agent | `verify_recovery(batch_id="SHJ-20261201")` | Reconciled 1,000 Sharjah orders, **AED 1,192,212.34** in both source and database, and a matching recovery receipt. |

The approved retry calls the executor and verifier again. It uses the existing receipt, inserts zero rows and leaves the total at 3,000. [Hosted investigation trace](evidence/s20/trace_link.txt) · [End-to-end execution evidence](evidence/s20/live_demo.json)

### Where to read the code

| File | Role |
|---|---|
| [app.py](app.py) and [demo.py](demo.py) | Streamlit workflow and command-line demo |
| [agent/workflow.py](agent/workflow.py) and [runtime.py](runtime.py) | Investigation, planning and review, tool registration, verification, model configuration and tracing |
| [agent/](agent/) and [utils/llm_client.py](utils/llm_client.py) | Reused course agent, planner, reflection, memory and provider code |
| [pipeline.py](pipeline.py) | Dataset generation, validation, approval enforcement, transactions and audit |
| [runbooks.py](runbooks.py), [kb/](kb/) and [skills/](skills/) | Retrieval, operational procedures and incident skills |
| [local_api.py](local_api.py), [diagnostics.py](diagnostics.py) and [mcp_server.py](mcp_server.py) | HTTP and MCP diagnostic services and clients |
| [tests/](tests/), [evals/](evals/) and [evidence/](evidence/) | Regression tests, golden tasks, red-team cases and course evidence |

## Quick start on Windows

Use Python 3.11 or newer. From the coursework repository root, run `Set-Location "capstone project"` in PowerShell. If you opened the capstone folder directly, start below.

```powershell
python -m venv .venv
$capstonePython = ".\.venv\Scripts\python.exe"
& $capstonePython -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
$env:RECOVERY_WRITES_ENABLED = "true"
& $capstonePython -m streamlit run app.py
```

Open the local Streamlit address. The default uses real CSV, SQLite, and runbook files with scripted model responses. Use the **Live model** control for genuine tool selection. Set `GROQ_API_KEY` and an enabled tool-calling model in your local `.env`. The unchanged course wrapper handles native tools for Groq, OpenAI, and Ollama. Its Gemini completion interface lacks native tools, so this capstone uses Groq for remote runs.

The first semantic search needs the CPU MiniLM model in the local Hugging Face cache. Lexical retrieval is available for credential-free fixture tests. Select **semantic** to use Sentence Transformers and FAISS. The saved index is keyed to the model and runbook contents. `PIPELINE_DATA_DIR` selects the root for synthetic databases and traces. `RECOVERY_WRITES_ENABLED` defaults to false. `PIPELINE_OPERATOR` is a local demo label, with one trusted operator per application instance.

## Run the synthetic incident

1. Select **Missing batch**. In **Overview**, check for 2,000 of 3,000 orders and zero for Sharjah.
2. Under **Investigation**, click **Start Investigation**. Expand the plan and tool results to see how the agent found the batch and cited the runbook.
3. Under **Recovery**, check the proposal and click **Approve**. Look for 3,000 total orders and verified Sharjah counts and totals.
4. Click **Retry approved operation** and check for zero inserts. Open **Audit history** to review the approval, receipt and verification.

For the same workflow in the terminal:

```powershell
$env:RECOVERY_WRITES_ENABLED = "true"
& $capstonePython demo.py --root .runtime/cli --reset --approve
& $capstonePython demo.py --root .runtime/live --reset --approve --live
```

The root holds four independent scenarios. A duplicate case distinguishes identical and conflicting repetitions. A missing header produces a hold. A healthy case returns current counts without a recovery proposal. The explicit `--approve` flag records operator approval for the isolated synthetic run.

## HTTP and MCP

Start the real loopback API in one terminal and use the same data root and scenario in the dashboard or other terminal.

```powershell
# Terminal 1
.\.venv\Scripts\python.exe local_api.py --root .runtime --scenario missing --port 8765

# Terminal 2
.\.venv\Scripts\python.exe demo.py --transport http --root .runtime
.\.venv\Scripts\python.exe demo.py --transport mcp --root .runtime/mcp --reset --approve
```

The MCP client starts `mcp_server.py` over stdio, validates and registers its advertised tool schemas, and records the server name on diagnostic events. The server exposes status and logs. The Python application keeps replay behind its approval boundary.

## Transaction and verification

The approval binds the operator, operation, incident, batch, and SHA-256 of the inspected source. A changed source or expired approval requires a new proposal. An edited review note creates a new approval object. The replay scans for conflicting rows before inserting. SQLite commits new orders and the receipt together, protected by the order ID primary key. A retry of the same approval returns the original receipt with zero added rows. The verifier independently compares order IDs, record values, and totals in integer fils. Conflicts and partial outcomes remain visible for follow-up.

## Tests and evaluation

```powershell
& $capstonePython -m pytest -q
& $capstonePython failure_suite.py
& $capstonePython -m evals.run_evaluation
& $capstonePython -m evals.run_evaluation --retrieval semantic
& $capstonePython -m evals.run_evaluation --live --variant C
& $capstonePython -m evals.record_evidence --mcp
```

Offline fixture comparisons use fresh databases for each case. The live and retrieval reports identify their model or backend, and the dashboard reads the saved results. The preserved provider wrapper does not return token counts or billed cost.

The offline run passed 38 regression tests. Each fixture variant passed all five golden tasks and eight red-team cases. Planning and reflection added model calls in these scripted tests, so this comparison measures overhead with fixed responses. In the first live run, three of five cases passed and two hit the provider rate limit. Both rate-limited cases passed when run again. Semantic retrieval found the expected runbook in the top three for all ten questions at all three tested weights, so the application keeps weight 0. [Golden and retrieval summary](evidence/s20/golden.txt) · [Live recovery proof](evidence/s20/live_demo.json)

[Evaluation results](evals/results/) · [Run proof](evidence/s20/run_proof.txt) · [Local trace](evidence/s20/local_trace.json) · [Approval gate proof](evidence/s21/gate_proof.txt)

Set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` to upload sanitized trace events to your LangSmith project. A verified hosted trace URL is saved only when returned by LangSmith. Local traces are written under the selected scenario. [Trace status](evidence/s20/trace_link.txt) · [Data governance](evidence/s21/governance_map.md) · [Standards cards](evidence/s21/standards_cards.md)

## Limits of the demo

The project uses a single trusted local operator, local files, and synthetic data. Production deployment would need identity-based authorisation, stronger audit retention, monitored recovery, and backup and restore procedures. The current replay policy covers a validated batch that timed out before writing. Conflicting duplicates, schema drift, partial imports and unsupported claims go to human review.
