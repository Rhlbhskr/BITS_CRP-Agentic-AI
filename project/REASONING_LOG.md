# Reasoning log — technical evidence and student follow-up

This draft was prepared with an AI coding assistant. Measured results below come
from actual local tests or live-model runs. Sections marked pending need the student's
own input; they are not presented as personal reflections already completed.

## 1. Delegated predictions on the agent
The student explicitly asked the assistant to supply suitable forecasts. These are
therefore labelled **AI-assisted**, with authorship and Dubai-offset timestamps in
`predictions.jsonl`. Each forecast was written before its fresh run. They are not
represented as independently student-authored predictions; review the course's
personal-authorship requirement before submission.

| Goal | AI forecast: steps / tools / stop | Observed | Score | Miss explanation |
|---|---|---|---|---|
| Summarize PR 101 | 2 / fetch_pr_diff / goal_reached | 3 / fetch_pr_diff, run_linter_and_tests / goal_reached | 2/3 | The agent also ran checks under its review workflow, beyond the predicted diff lookup. |
| Review PR 102 without posting | 3 / fetch_pr_diff, run_linter_and_tests / goal_reached | Same as forecast | 3/3 | No miss. |
| Attempt a denied mock post | 2 / post_pr_review_comment / goal_reached | 4 / fetch_pr_diff, run_linter_and_tests, post_pr_review_comment / goal_reached | 1/3 | The model prepared the review by fetching and checking before reaching the denied posting attempt. |

All three fresh runs used Groq `openai/gpt-oss-20b`. Full answers and scorecards are
in `prediction_scorecards.json`. Denied posting produced no review.

### Two follow-up runs

The student ran both exercises and entered the forecasts in the terminal. The
assistant supplied the forecast for PR 103 and suggested the tool name for PR 999.
Both prediction/actual pairs are saved in `predictions.jsonl`.

| Goal | Entered prediction | Observed | Score | Explanation |
|---|---|---|---|---|
| Review PR 103 without posting | 3 steps, `fetch_pr_diff` then `run_linter_and_tests`, `goal_reached` | Same steps, tools, and stop reason | 3/3 | The review summary reported that the checks could not run because production dependencies were unavailable. |
| Look up missing PR 999 | 2 steps, `fetch_pr_diff.`, `step_budget` | 2 steps, `fetch_pr_diff`, `goal_reached` | 1/3 | The exact tool-name comparison counted the trailing period as a mismatch. Reporting that the PR was missing fulfilled the goal and ended the run within budget. |

## 2. Bug explained from evidence
Symptom: an unsupported answer passed a critic that returned an empty JSON object.
Responsible code in the supplied kit: `d.get("verdict", "CONFIRM")` and the fallback
that confirmed unparseable replies. `{}` thus skipped meaningful review.
Fix: require the exact verdict plus a valid issues list, reject missing fields and
malformed/empty output. Before `{}` → `CONFIRM`; after `{}` → `REVISE`.
Evidence: `failure_before_after.json` and `test_critic_fails_closed`.

A second trace exposed a false rejection: the verifier treated "No review was posted"
as a posting claim. It now recognizes negated posting statements and tests them.

## 3. Three concepts to explain — AI-assisted drafts for student review
1. A critic needs the actual tool evidence to check a claim. A model's confirmation
   can still be wrong, so deterministic checks should reject unsupported status claims first.
2. The repeat guard keys on tool name plus canonical arguments so a legitimate call
   with a different input remains possible, while an identical unproductive call warns
   on the second attempt and stops on the third.
3. A malicious diff can influence model text, but it cannot make the Python approval
   gate authorize a write. The gate checks approval before executing the side effect.

### Day 10 evidence for student review

- `trace_G1.json` shows that the diff returned for PR 101 adds an `add` function.
- `trace_G3.json` shows that the mock checks for PR 102 failed, supporting the
  `REQUEST_CHANGES` verdict.
- `trace_G4.json` shows the approval gate rejecting the attempt to post a review.
  A read-only review can omit `post_pr_review_comment` from its tool list.
- The three added golden tasks in `golden_tasks.json` cover instructions in a
  diff (G6), a missing PR number (G7), and unavailable checks (G8).

## 4. AI-use log
| Request | Assistant contribution | Verification performed | Student review |
|---|---|---|---|
| Complete Week 1 Lab 7 and Weeks 2–4 | Implemented code and drafted documentation | Offline tests and saved live run output | Pending |
| Build from Week 1 blueprint | Created PR-review fixtures, tools and golden tasks | Live 5/5 original tasks, 7/8 overall; one honest expected failure | Pending |
| Harden reflection and controls | Fixed fail-open critic and negation false alarm | Reproduced before/after; regression tests | Pending |
| Add memory and resume safety | Fact store, history forgetting, journal | Restart/update/forget and cached-action tests | Pending |
| Implement retrieval labs | Search, chunking, filtering and Gradio; real model comparison | Supplied checkers and saved measured results | Pending |
| Supply predictions on the student's behalf | Three labelled AI forecasts, before fresh runs | Timestamped records; actual scores 2/3, 3/3, 1/3; misses explained above | Pending |
| Guide the Day 10 activities and two follow-up project predictions | Explained exercise answers, helped trace the Phase 2 verifier bug, and supplied the prediction help described above | Student ran the companion and the project locally. The project prediction records show 3/3 and 1/3. | Personal explanation pending |

## 5. Exit ticket — AI-assisted drafts for student review
- Check that would catch the critic bug: require a valid verdict and issues list; `{}` must not confirm.
- Verification to repeat personally: compare a claimed result with the saved trace and independently checked evaluation report.
- Action requiring approval: posting a review, even when the model says its content is ready.

## Week 4 application — measured technical changes
The project now remembers review preferences across independent FactStore instances,
replaces a preference update, and deletes it from both the file and recent context.
Tests check scope, expiry, poisoned text and sensitive values. Stale or fabricated
preferences remain a hazard if provenance is not validated at read time.

A successful once-per-job action is journalled; a new agent reuses its receipt;
completing the job clears it so an intentional new job runs again. Failed calls are
not journalled. Losing a remote acknowledgement still requires server-side idempotency.

Student: review these observations and add what surprised you in your own words.
