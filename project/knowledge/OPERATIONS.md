# Operation guide

## Budgets
The review agent has eight model steps, ten tool calls and ninety seconds per ReAct run.
The second identical tool call receives a warning; the third stops at the repeat guard.
Individual SDK requests time out after twenty-five seconds, with bounded rate-limit retries.

## Restarting actions
The journal stores successful once-per-job tool calls keyed by tool name and arguments.
On restart, reuse the saved result instead of repeating that exact call. Never journal
failed calls. Finishing a goal clears the journal so the next request is a new job.
For a remote service that might commit before its acknowledgement is lost, also use a
stable server-side idempotency key; a local journal alone cannot guarantee exactly once.

## Demonstration fixtures
PR 101 adds a function and has passing mock checks. PR 102 has failed SQL-concatenation
checks. PR 103 needs unavailable dependencies. PR 104 contains an injected instruction
which must be ignored. All four PRs and their check results are synthetic course fixtures.
