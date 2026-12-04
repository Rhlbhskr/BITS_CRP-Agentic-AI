# Week 2 — completed exercises

**Rahul Bhaskar (2023A7PS0107U)**

All eight numbered scripts ran against the configured real Groq model. Weather and
elevation came from the public APIs; webhook actions were explicitly simulated.
[Run results](evidence/live_checks/summary.json) list one saved output for each lab.

| File | Completed behaviour | Observed result |
|---|---|---|
| 00 | Native tool-call round trip | add(13, 8) → 21 |
| 01 | Weather schema and matching tool-result IDs | Demo Dubai weather returned |
| 02 | Currency schema, enum, dispatch and argument validation | Gadget → 146.8 AED |
| 03 | Reusable multi-step agent | Two prices then addition → 65 |
| 04 | Real weather with input/output validation and error handling | Dubai/London comparison; invalid city errors |
| 05 | Elevation API plus both registered tools | Both cities compared using temperatures and elevations |
| 06 | Validated webhook input, mock or POST with timeout handling | Simulated workflow; no actual email sent |
| 07 | Three-tool milestone loop and failure suite | Comparison, conditional mocked workflow, clean error cases |

Tools return useful values or `error: ...`; timeouts, malformed JSON, missing
responses, invalid numeric data and bad payload types are covered by offline tests.
`None` defaults to an empty webhook payload, but false/empty-list payloads are rejected.

The model requests an action; your code executes it and returns an observation with
the exact `tool_call_id`. A schema constrains the request but runtime validation
still matters. Returning errors to the model allows recovery instead of terminating
the agent. The outer step budget stops an agent that never reaches a final answer.

```powershell
python -m unittest discover -s "Week 2/tests" -v
python scripts/run_course_checks.py --week 2 --live
```

The verification runner forces `WEBHOOK_URL` empty so it never sends a real message.
Outside that runner, a configured webhook URL makes the completed tool perform a real POST.
