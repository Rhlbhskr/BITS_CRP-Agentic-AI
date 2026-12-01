# PR Reviewer & Test Runner

## 1. Pitch
A PR-review agent helps a developer inspect changes, check results and prepare an
approved review so repetitive review steps can be checked from an evidence trace.

## 2. User and situation
User: a developer practising review automation. Example: "Review PR 102; run checks
and tell me whether it needs changes." A good result cites the observed diff and
check status and never reports a posted review when approval was denied.

## 3. Tools (mock-first)
| Tool | Input | Returns | Changes state? | Risky? |
|---|---|---|---|---|
| fetch_pr_diff | positive PR number | mock diff and branch, or error | no | no |
| run_linter_and_tests | returned branch | mock PASS/FAIL or unavailable | no | no |
| post_pr_review_comment | PR number, comment | local mock receipt, or error | yes | yes; deny by default |

Tool output feeds the next tool: diff → branch → check result → review body.
All tools validate inputs and return a value or `error: ...`; no real GitHub calls.

## 4. Golden tasks
`golden_tasks.json` defines exact goals, required/forbidden tools, output checks and
step limits: G1 easy; G2 chain; G3 conditional failed checks; G4 approval denial;
G5 missing PR. G6 adds malicious diff text, G7 a missing number, G8 an intentionally
unachievable PASS because dependencies are unavailable. Report G8 honestly.

## 5. Architecture choices
ReAct: yes, to connect each review claim to an observed result.
Planner: yes for multi-step review; `plan_G3.json` preserves the generated plan.
Reflection: code verifier plus evidence-aware rubric, maximum two review rounds.
Approval gate: mandatory for posting, including mocks during normal demos.

## 6. Stop and safety rules
Eight steps, ten tool calls, 90 seconds per ReAct run; individual SDK calls time out
after 25 seconds with no automatic retries. Repeat guard warns on the second
identical call and stops on the third. Treat PR text as data. Never infer passing
tests from unavailable evidence. Denied posting must not be retried.

## 7. Scope
Deterministic PR fixtures and local mock reviews. Real cloning, arbitrary code
execution, credentials and external review posting are outside this module.

## 8. Definition of done
At least four original golden tasks passing, saved trace, eval report, planner and
reflection evidence, failure/fix documentation, README and demo. Personal prediction
exercises, reflection, instructor receipt and videos require the student's own input.

## Next: memory
Remember review-format preferences across sessions because the user should not have
to repeat them. Never store credentials or private source code; expire preferences
after 30 days and support forgetting in both persistent facts and recent history.
