# BITS Pilani Dubai Agentic AI Coursework

This repo has my labs from the 2026 Agentic AI Engineering course. The files I
worked on are in each week's `skeleton/` folder. The `trainer/` folders hold course
reference examples where they were provided.

For the capstone, I worked on a small pull request reviewer. It reads a sample
diff, checks the mock test results, and explains its verdict. Posting a review
requires approval, and the demo uses a local mock for that step. [Project notes](project/README.md)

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
python project/run_demo.py
```

The lab results are in the [course notes](COURSE_PROGRESS.md) and the
[validation report](VALIDATION_REPORT.json). The [reasoning log](project/REASONING_LOG.md)
records where I used AI help and how the results were checked.
