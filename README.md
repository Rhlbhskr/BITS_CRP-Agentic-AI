# BITS Pilani Dubai Agentic AI Coursework

**Rahul Bhaskar (2023A7PS0107U)**

This repo contains my final capstone and the labs I worked on during the 2026
Agentic AI Engineering course.

## Capstone — Agentic Data Pipeline Recovery System

I built a Streamlit dashboard that helps an on-call data engineer investigate a
failed retail sales import. The investigation agent checks branch counts, reads
ingestion logs, inspects the source CSV, and cites a recovery runbook. An operator
reviews and approves the proposed replay. Python writes the approved recovery to
SQLite, and a separate read-only verification role checks the recovered orders
against the source.

In the demo, Sharjah's import fails and the database starts with **2,000 of 3,000
orders**. The approved replay restores **1,000 orders**. The verifier confirms the
counts and sales totals, and retrying the same operation inserts **zero** rows.

[Architecture and tool calls](capstone%20project/README.md#architecture) ·
[Project specification](capstone%20project/PROJECT_SPEC.md) ·
[Presentation guide](capstone%20project/PRESENTATION.md) ·
[Live recovery evidence](capstone%20project/evidence/s20/live_demo.json) ·
[LangSmith trace](capstone%20project/evidence/s20/trace_link.txt)

### Run the capstone locally

Use Python 3.11 or newer. From the repository root in PowerShell, run these
commands and open the local URL printed by Streamlit.

```powershell
Set-Location "capstone project"
python -m venv .venv
$capstonePython = ".\.venv\Scripts\python.exe"
& $capstonePython -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
$env:RECOVERY_WRITES_ENABLED = "true"
& $capstonePython -m streamlit run app.py
```

1. Select **Missing batch** and check that **Overview** shows 2,000 orders.
2. Open **Investigation**, click **Start Investigation**, and expand the tool
   results to see the Sharjah batch and runbook `RB-001`.
3. Open **Recovery**, review the proposal, and click **Approve**. Check for
   3,000 orders and a verified result.
4. Click **Retry approved operation** and confirm that zero rows were inserted.

**Scripted fixture** mode starts with fixed model responses and works without
an API key. The demo still uses real CSV files and SQLite transactions on
synthetic data. To let Groq choose the tools, put your key in the capstone's local
`.env` as `GROQ_API_KEY`, restart Streamlit, and select **Live model**.
[Full setup and test instructions](capstone%20project/README.md#quick-start-on-windows)

## Labs

- [Week 1](Week%201/README.md) covers the first agent loop.
- [Week 2](Week%202/LAB_NOTES.md) adds tool calls, weather APIs, and a mock webhook.
- [Week 3](Week%203/README.md) covers traces, planning, and evaluation.
- [Week 4](Week%204/LAB_NOTES.md) adds memory, restart recovery, and document search.
- [Week 5](Week%205/README.md) compares vector search with reranking and tests whether answers are backed by sources.
- [Week 6](Week%206/README.md) ties together routing, MCP tools, and escalation.

## Run the course labs locally

Use Python 3.11. Install the dependencies and use the example file to set up
your model provider and API key in a local `.env`. [.env.example](.env.example)

```powershell
python -m pip install -r requirements.txt
python "Week 1/skeleton/00_setup_check.py"
python "Week 3/skeleton/01_react_agent.py"
```

## Evidence to review

- [Week 3 ReAct prompt comparison](Week%203/evidence/prompt_comparison.json) and [Session 10 exercises](Week%203/mechanisms/README.md)
- [Week 4 memory experiments](Week%204/evidence/s11/) and [lab results](Week%204/evidence/recheck/summary.json)
- [Week 5 search and agent results](Week%205/README.md#recorded-results)
- [Week 6 orchestration results](Week%206/README.md#assessment) and [Day 21 standards cards](evidence/s21/standards_cards.md)
