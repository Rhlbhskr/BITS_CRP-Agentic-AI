# Coursework progress — 1 December 2026

Technical work through Week 6 is implemented and verified in this workspace.
The [validation report](VALIDATION_REPORT.json) indexes the checks and integration
evidence. The PR and support examples use fictional records.

## Week 1 — Lab 7 complete
- Native calculator schema and tool-calling loop implemented.
- All four challenges implemented: second tool, budgeted reflection, safe validated
  execution and the ten-line MCP explanation.
- Twelve offline tests passed; real Groq examples returned **180** and **155**,
  with critic confirmation.
- Details: [Lab 7 notes](Week%201/LAB_07_NOTES.md).

## Week 2 — all eight scripts verified live
- Setup round trip returned **21**.
- Weather schema and function dispatch completed; currency example **146.8 AED**.
- Reusable agent chained prices and addition to **65**.
- Temperature and elevation tools validate inputs and API responses and return errors.
- Webhook supports mocks and a real configured endpoint; verification forced mocks.
- The milestone combines all three tools, with a failure suite and real API calls.
- Six offline test groups passed. Logs are under `Week 2/evidence/`.
- The corrected Lab 6/7 output explicitly says simulated emails were not sent.
- The student reran all eight scripts in PowerShell. Week 2 files are staged.

## Week 3 — technical project implemented; personal submission pending
- ReAct, planner, reflection, control comparison and optional LangGraph labs ran live.
- Missing reference files 02–04 were added using the supplied course kit.
- The PR Reviewer & Test Runner project grows the student's Week 1 blueprint.
- The spec, three mock tools, risky approval gate, trace, plan, code verifier,
  reflection, budgets, repeat guard, eight golden tasks and eval report are present.
- Live evaluation: **5/5 original tasks, 7/8 overall**, average **2.4 steps**.
- G8 is an honestly reported expected failure: unavailable dependencies cannot prove PASS.
- A reproduced fail-open critic bug was fixed; malformed reviews now fail closed.
- The project's corrected reflection report is **confirmed**.
- The student completed all four interactive mechanism activities with guidance.
  The scores were **3/3, 3/3, 2/3, and 2/2**. Both bug-hunt phases were recorded
  and the Day 10 receipt was generated locally.
- The weaker-prompt comparison ran live: both variants used **3 model steps and 2
  tools**, giving the same correct **24 C** difference.
- Three delegated AI-assisted predictions were logged before fresh runs and scored
  **2/3, 3/3, 1/3**; misses and authorship are recorded in the reasoning log.
- Two later project prediction runs scored **3/3** and **1/3**. The reasoning log
  records the assistant's contribution to each forecast.
- Main entry: [project README](project/README.md).

## Week 4 — local labs and real retrieval verified
- Normal and hard payment-resume lab: **all three checks passed**, total **790 AED**.
- Persistent chatbot: **all six checks passed**.
- Search, chunking, filtering and Gradio: all supplied local checks passed.
- Chunking: small **10/20**, medium **8/20**, structure **19/20**.
- Metadata filtering improved the demo **3/12 → 12/12**.
- Real embeddings: MiniLM **10/10**, BGE-small **9/10**, multilingual **10/10**.
- Project policy retrieval: small **8/8**, medium **7/8**, structure **8/8**.
- Project memory and journal cover persistence, replacement, forgetting from both
  sources, expiry, ownership, poisoned/sensitive values and successful action reuse.
- Eighteen project tests cover, among other cases, an acknowledgement that could otherwise
  reintroduce a forgotten preference.
- Memory-pressure experiment and analysis checker passed: minimum window **20 turns**,
  full retention **100%**, summary strategy **87.5%**.
- Poisoned-memory ablation completed all **114 real-model runs**, and the findings
  checker passed: **7 invalid entries**, **8 influential entries** (5 invalid, 3 legitimate).
- The project's live memory check passed for save, restart recall, replacement and
  forgetting before and after restart. The retrieval-agent hand-off passed both
  locally and in the explicitly approved live Groq check.
- Notes: [Week 4 lab notes](Week%204/LAB_NOTES.md).
- The 1 December recheck passed all **16** checks, including both sealed
  Session 11 reports and the capstone's semantic search interface.

## Week 5 — eight vector search and grounded-agent labs

- FAISS and Chroma indexed the same **84** chunks and agreed on the sample searches.
- The BGE encoder achieved **9/10** for both vector-only search and reranking
  at 0.25 keyword weight. Reranking recovered E-4210 and displaced the
  microphone compatibility result.
- The grounding grader matched **10/10** human labels. The research hand-off and
  graph each passed **3/3** cases. The review loop stopped at three drafts.
- Live chat used Groq. Embedding checks used the locally cached BGE model.
- [Week 5 labs and evidence](Week%205/README.md)

## Week 6 — ten orchestration labs and both standards cards

- The supervisor routed **6/6** questions correctly. Local LangSmith traces
  verify one search per traced question and record the MCP server for each call.
- The MCP agent selected the correct tool for **4/4** cases, and the two-server
  agent selected the correct server for **4/4**.
- Both real CrewAI and the course stand-in exercised the research hand-off and
  parallel specialists. The real CrewAI run also exercised manager-led delegation.
- The imported n8n workflow acknowledged requests on localhost and rejected
  missing, blank, and numeric order IDs. Its acknowledgements are for the demo.
- The integrated desk routed **3/3** examples correctly. Lab 18 scored **6/6**
  each for routing, grounding, and escalation.
- [Week 6 labs and evidence](Week%206/README.md) · [Day 21 standards cards](evidence/s21/standards_cards.md)

## Student-owned items remaining
1. Review the AI-assisted reasoning log, Session 11 analysis, and Day 21 cards.
   Confirm that the Week 4 experiments use the instructor-assigned roster number.
2. Submit the generated Day 10 receipt in the instructor's form if still pending.
3. Check with the instructor whether the AI-assisted project forecasts count.
   If independent forecasts are required, use `python project/run_demo.py --mode predict`.
4. Give or record the 90-second project demo. Obtain the three assigned prompts
   from the instructor and record the 3–4-minute personal walkthrough.
5. Review, commit, push, and submit the required coursework.

[Demo and submission checklist](project/DEMO_AND_SUBMISSION.md) gives the exact commands.

## Reproduce checks
```powershell
python -m unittest discover -s "Week 1/tests" -p "test_advanced_agent.py" -v
python -m unittest discover -s "Week 2/tests" -v
python -m unittest discover -s project/tests -v
python scripts/run_course_checks.py --week 2 --live
python scripts/run_course_checks.py --week 3 --live
python scripts/run_course_checks.py --week 5
python scripts/run_course_checks.py --week 5 --live --labs '04,06,07,08'
python scripts/run_course_checks.py --week 6
python scripts/run_course_checks.py --week 6 --live
python scripts/compare_embeddings.py
python project/retrieval.py
python project/search_app.py --check
```
Live commands use the existing provider/model and require network access. The real
embedding comparison downloads public models into the ignored `.cache` folder.
Saved provider errors and interim failures remain in historical logs; use the latest
reports and supplied checkers for current results.

The configured Qwen model reached its daily allowance after the main experiments.
Final memory/planner/prompt/retrieval checks and delegated prediction runs used the
available Groq `openai/gpt-oss-20b` model through a process-only override. `.env` was
not changed. Automatic review initially blocked the live policy export; the student
then explicitly approved it, and the approved check completed successfully.
