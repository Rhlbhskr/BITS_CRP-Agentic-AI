# Week 6 — Agent orchestration and evaluation

**Rahul Bhaskar (2023A7PS0107U)**

| Lab | Exercise |
|---|---|
| 09 | Route questions to the warranty, technical, or human specialist. |
| 10 | Name tracing spans and reduce each question to one search. |
| 11 | Pass a Researcher's cited notes to a Writer through a CrewAI task. |
| 12 | Compare sequential, parallel, and manager-led work. |
| 13 | Serve knowledge search and order status over MCP using stdio. |
| 14 | Discover tool schemas at runtime and dispatch calls to the MCP server. |
| 15 | Route discovered tools to two MCP servers and record the boundary in the trace. |
| 16 | Send an escalation payload and report the workflow outcome. |
| 17 | Combine graph routing, MCP search, and escalation. |
| 18 | Score routing, grounding, and escalation against six golden tasks. |

## Run

Install the root requirements and keep the earlier chat configuration. Week 6
uses the same embedding settings as Week 5. Labs 11 and 12 can use CrewAI when
installed, or the course's Python stand-in backed by the configured chat model.

```powershell
python scripts/run_course_checks.py --week 6
python scripts/run_course_checks.py --week 6 --live
python "Week 6/skeleton/12_patterns.py" --manager
```

The check runner disables hosted tracing and selects the local stand-in for
n8n. For a hosted LangSmith trace, configure a key and enable tracing in a
normal run of Lab 10 or 15. `COURSE_STUDENT_LABEL` sets the label in Lab 10.

## Escalation workflow

The [workflow export](n8n/escalation.workflow.json) accepts an order ID, reason,
and question through a POST webhook. It returns a demo acknowledgement and
returns `ok: false` for a missing order ID. Import the JSON into n8n, publish it,
and set `N8N_WEBHOOK_URL` to the production URL for that workflow. The demo
acknowledgement records a ticket reference. It leaves notification delivery
to a separately configured workflow.

[n8n webhook response documentation](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.respondtowebhook/)

## Assessment

The six golden tasks cover an answer from each specialist, two explicit
escalations, a warranty question the desk should abstain from, and a complaint
phrased as a warranty question. The grader requires citations where the task
asks for evidence and checks that every cited ID appears in the retrieved
results. Tests on six fictional cases support a supervised demo. Before
shipping, add repeated runs covering failure to reach support, repeated
escalation requests, and answer claims that use real citations incorrectly.

[MCP and mock escalation checks](evidence/offline_checks/summary.json) ·
[Orchestration checks](evidence/live_checks/summary_09_10_11_12.json) ·
[Integrated desk checks](evidence/live_checks/summary_14_15_17_18.json)

[CrewAI verification](evidence/crewai/summary.json) ·
[Local LangSmith traces](evidence/local_traces/summary.json) ·
[Local n8n verification](evidence/local_n8n/summary.json)

[Day 21 standards cards](../evidence/s21/standards_cards.md)
