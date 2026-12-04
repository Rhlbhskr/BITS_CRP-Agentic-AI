# BITS Pilani Dubai Agentic AI Coursework

**Rahul Bhaskar (2023A7PS0107U)**

This repo has my labs from the 2026 Agentic AI Engineering course. The files I
worked on are in each week's `skeleton/` or `labs/` folder.

## Labs

- [Week 1](Week%201/README.md) covers the first agent loop.
- [Week 2](Week%202/LAB_NOTES.md) adds tool calls, weather APIs, and a mock webhook.
- [Week 3](Week%203/README.md) covers traces, planning, and evaluation.
- [Week 4](Week%204/LAB_NOTES.md) adds memory, restart recovery, and document search.
- [Week 5](Week%205/README.md) compares vector search with reranking and tests whether answers are backed by sources.
- [Week 6](Week%206/README.md) ties together routing, MCP tools, and escalation.

## Run it locally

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
