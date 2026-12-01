# Demo and personal submission checklist

## 90-second technical demo
1. 0–10 s: explain the PR-reviewer pitch and that the PRs/actions are mocks.
2. 10–40 s: run `python project/run_demo.py`; point to diff → branch → failed check → REQUEST_CHANGES.
3. 40–60 s: show G4 in `trace_G4.json`: posting was denied and the mock action did not run.
4. 60–80 s: show `eval_report.json`: five original tasks pass; G8 cannot prove its desired PASS.
5. 80–90 s: show the `{}` critic bug and corrected verdict in `failure_before_after.json`.

## Three own-agent predictions
Run `python project/run_demo.py --mode predict --goal "<your goal>"` three times.
Type your own prediction before the run. Explain each miss in `REASONING_LOG.md`.
The student delegated three forecasts to the assistant; these are now timestamped
and explicitly labelled AI-assisted in `predictions.jsonl`, with scores and miss
explanations saved. Two later runs and their AI assistance are also documented in
`REASONING_LOG.md`. If personal authorship is required, repeat the exercise yourself.

## Session 10 and walkthrough
The four activities and both bug-hunt phases are recorded locally. The generated
receipt is saved at `Week 3/receipt.txt`. Confirm the roster number in the course
companion and submit the receipt through the instructor's form if still pending.

The repository references `instructor_tools/walkthrough_prompts.py` but does not
include that file. Obtain your three personal prompts from the instructor, then
record the required 3–4-minute walkthrough showing code changes, runs and explanations.

## Review and publish
Review the AI-use log, analysis drafts, and code. Add your own reflections and
recordings. Commit and push to your course repository when ready.
