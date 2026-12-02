# PR Reviewer & Test Runner
An agent that reads mock PR diffs, checks mock test results and prepares an approved local review.

## Run
From the repository root, install `requirements.txt` and keep your provider settings in `.env`:
```powershell
python project/run_demo.py
python project/run_demo.py --mode plan
python project/run_demo.py --mode reflect
python project/run_demo.py --mode eval
python -m unittest discover -s project/tests -v
```

## Tools
`fetch_pr_diff` reads a fixture; `run_linter_and_tests` reads its mock results;
`post_pr_review_comment` creates a local mock receipt and requires approval.
Normal demos deny posting. The G2 evaluation approves only the local mock.

## Results
Live Groq evaluation: **5/5 original tasks; 7/8 overall; average 2.4 steps**.
G8 intentionally cannot obtain passing checks from unavailable dependencies. Its
desired PASS outcome fails honestly; quoting a refusal cannot make it pass.
[Evaluation report](eval_report.json) · [Main trace](trace.json) ·
[Approval denial](trace_G4.json) · [Expected failure trace](trace_G8.json) · [G3 plan](plan_G3.json)

## Failure found and fixed
The provided critic treated `{}` as `CONFIRM`. The project validates the verdict
and issues explicitly and treats malformed output as `REVISE`, eventually
`unverified`. `failure_before_after.json` records the reproduced change. Tests also
cover the verifier's former false alarm on the truthful phrase "No review was posted."

## Week 4 additions
`python project/demo_memory.py` remembers allowed preferences for user u107,
replaces updates, expires them after 30 days and clears history when forgetting.
The action journal reuses successful exact calls after interruption and starts a new
job after completion. Real remote writes would also need server idempotency keys.

`python scripts/compare_embeddings.py` downloads and compares three real models.
The existing Python installation needed the compatible Hugging Face client in an
isolated cache: `python -m pip install --target .cache/embedding-deps --no-deps "huggingface-hub>=0.23.2,<1.0"`.
Then `python project/retrieval.py` compares chunking on the project's policy docs,
`python project/search_app.py` opens a Gradio search server, and
`python project/run_demo.py --knowledge --goal "Look up the policy: does posting need approval?"`
adds retrieved policy evidence to the agent. Models stay in the ignored workspace cache.

## Personal deliverables
Three explicitly delegated **AI-assisted** forecasts were timestamped before fresh
runs; their scores are **2/3, 3/3, 1/3** with misses explained in `REASONING_LOG.md`.
Use `--mode predict` if the instructor requires independently student-authored forecasts.
The student completed Session 10's interactive exercises and generated a local
receipt. The [submission checklist](DEMO_AND_SUBMISSION.md) covers the instructor
form, 90-second demo, personal walkthrough, and submission.

Final live memory, controlled planner, prompt comparison and approved policy-retrieval
checks passed on Groq `openai/gpt-oss-20b` after the configured Qwen model reached its
daily token limit. `.env` was preserved. The original 7/8 evaluation and both memory
experiments used the configured Qwen model. Model provenance is saved with the reports.
