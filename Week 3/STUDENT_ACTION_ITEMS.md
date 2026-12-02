# Week 3 — Student Action Items

Tick these off as you go. Week 3 is where your agent starts to *reason*.

## Before Day 8 (Sat 10 Oct)
- [ ] Week 2 finished and pushed (`03_tool_calling_agent.py` = 65; `04_api_tool.py` robust)
- [ ] `LLM_PROVIDER` is **groq** (free), **openai**, or **ollama** (tool calling needs one)
- [ ] `python "Week 3/skeleton/00_arch_setup_check.py"` prints a FINAL answer (Dubai is hotter)
- [ ] Revise for the **End-of-Week-2 test** (taken at the start of Day 8)

## Day 8 — ReAct & reasoning traces (Sat 10 Oct)
- [ ] Sit the End-of-Week-2 test (solo, closed-notes)
- [ ] Watch the ReAct demo and code walkthrough

**Lab 1 — build the ReAct loop (`skeleton/01_react_agent.py`).** Everything else is
given; you write only the three parts inside `run()`:
- [ ] Run `00_arch_setup_check.py` — confirm multi-step tool calling works (Groq free)
- [ ] **TODO 1 · REASON** — `self.client.chat(messages, tools=self.schemas)`; the reply's text is the Thought
- [ ] **TODO 2 · STOP** — if `not result.wants_tools`: log the thought and `return result.text`
- [ ] **TODO 3 · ACT/OBSERVE** — append `result.raw_message`; run each tool; append the step to `self.trace`; append a `{"role":"tool", ...}` message
- [ ] Run it on "which is hotter now, Dubai or London?" — your trace should print like the demo
- [ ] Push your working `01_react_agent.py`

**Lab 2 — trace & compare.**
- [ ] Print the full trace; read it end to end
- [ ] Weaken the system prompt (drop "think step by step") and re-run the same goal
- [ ] Compare: what changed in the reasoning? how many steps each version took?
- [ ] *Stretch:* add a second tool and a goal that needs both
- [ ] *Optional:* try `05_langgraph_react.py` (`pip install langgraph`)
- [ ] Push your work

## Day 9 ? Planning agents (Mon 12 Oct)

- [ ] Run `skeleton/02_planner_agent.py` and read the plan and final answer.
- [ ] Check whether the plan obtains both city readings before asking for a comparison.
- [ ] Compare with the ReAct lab and explain which result each step depends on.

## Day 10 ? Reflection, control & evaluation (Wed 14 Oct)
Tonight is **concept-first**. Each idea: the instructor **explains** it with a worked example, **runs** a demo you follow, then you **try** new situations in your own terminal (you answer first, then the computer reveals the truth). AI is allowed; the terminal asks for YOUR answer first.
- [ ] Before 8 PM: know your **roster number**; in `Week 3/` run `git pull`, then `python mechanisms/run_mechanism.py check` (prints READY)
- [ ] Act 1 Reflection: watch `m1`, then `python mechanisms/run_mechanism.py m1 try`
- [ ] Act 2 Control: watch `m2`, then `... m2 try`; then the **bug hunt**: `python mechanisms/run_mechanism.py bug` (phase 1: NO AI for ~4 minutes; run it again for phase 2 - AI allowed)
- [ ] Act 3 Injection: watch `m3`, then `... m3 try`
- [ ] Act 4 Evals: watch `m4`, then `... m4 try` (read the table; defend a ship decision)
- [ ] End of session: `python mechanisms/run_mechanism.py receipt` and submit the ONE line (starts with `D10.`) in the Form

- [ ] Run `skeleton/03_reflection_agent.py` to see whether the comparison can be confirmed from the two readings.
- [ ] Run `skeleton/04_controllable_agent.py` and compare the normal run with the one-tool limit.

## Reflect (optional, 5 min)
- Where did a reasoning trace make a bug obvious that a bare answer would have hidden?
- Which stop condition would you add first to an agent you'd actually ship — and why?
