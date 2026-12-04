"""Data Pipeline Operations dashboard."""
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

from agent.course_memory import ConversationMemory
from agent.workflow import Preferences, execute_and_verify, scrub
from fixtures import ScriptedModel
from pipeline import Pipeline
from runbooks import Runbooks
from runtime import live_model, run_investigation, save_trace

TITLES = {
    "missing": "Missing batch", "duplicates": "Duplicate records",
    "schema": "Schema mismatch", "healthy": "Healthy pipeline",
}
TASKS = {"missing": "G2", "duplicates": "duplicates", "schema": "G3", "healthy": "healthy"}
GOALS = {
    "missing": "Investigate missing Sharjah orders after the failed batch.",
    "duplicates": "Investigate duplicate order IDs in batch SHJ-20261201.",
    "schema": "Investigate the schema mismatch in batch SHJ-20261201.",
    "healthy": "Report ingestion status for all branches.",
}
RESULTS = Path(__file__).resolve().parent / "evals" / "results"

st.set_page_config(page_title="Data Pipeline Recovery", layout="wide")
st.title("Data Pipeline Operations")
st.caption("Synthetic UAE retail reporting · Reporting date 1 December 2026")

with st.sidebar:
    st.header("Demo settings")
    scenario = st.selectbox("Scenario", list(TITLES), format_func=TITLES.get)
    model_mode = st.selectbox("Model mode", ("Scripted fixture", "Live model"),
                              index=1 if os.getenv("PIPELINE_MODE") == "live" else 0)
    transport = st.selectbox("Diagnostics transport", ("local", "http", "mcp"))
    retrieval = st.selectbox("Runbook search", ("lexical", "semantic"), key=f"retrieval-{model_mode}",
                             index=0 if model_mode == "Scripted fixture" else 1)
    variant = st.selectbox("Investigation", ("C", "B", "A"), format_func={
        "A": "A · ReAct", "B": "B · Planning and ReAct", "C": "C · Planning, ReAct and reflection",
    }.get)
    st.caption("Scripted mode uses real CSV and SQLite with fixed model responses.")

pipeline = Pipeline(os.getenv("PIPELINE_DATA_DIR", ".runtime"), scenario)
try:
    pipeline.initialize()
except (OSError, ValueError) as exc:
    st.error(str(exc))
    st.stop()
operator = os.getenv("PIPELINE_OPERATOR", "demo-operator")
prefs = Preferences(pipeline, operator)
context_key = f"conversation-{scenario}-{operator}"
st.session_state.setdefault(context_key, ConversationMemory(max_turns=5))
with st.sidebar:
    st.caption(f"Local operator · {operator}")
    enabled = os.getenv("RECOVERY_WRITES_ENABLED", "false").lower() == "true"
    st.caption("Recovery writes enabled for approved operations" if enabled else "Recovery write kill switch is active")
    with st.expander("Report preference"):
        st.write(prefs.recall() or "No preference saved.")
        preference = st.selectbox("Detail level", ("brief", "detailed"))
        if st.button("Save preference"):
            prefs.remember(preference)
            st.rerun()
        if st.button("Forget preference"):
            prefs.forget()
            st.session_state[context_key] = ConversationMemory(max_turns=5)
            st.rerun()
    confirm_reset = st.checkbox("Confirm reset of the selected synthetic scenario")
    if st.button("Reset Demo", disabled=not confirm_reset):
        pipeline.initialize(reset=True)
        for key in (f"result-{scenario}", f"execution-{scenario}", context_key):
            st.session_state.pop(key, None)
        st.rerun()

out = pipeline.get_pipeline_status("all")
if not isinstance(out, dict):
    st.error(out)
    st.stop()
kpis = st.columns(4)
kpis[0].metric("Expected records", f"{out['expected']:,}")
kpis[1].metric("Ingested records", f"{out['actual']:,}")
kpis[2].metric("Completeness", f"{out['completeness']:.1f}%")
kpis[3].metric("Open branch incidents", sum(row["status"] != "healthy" for row in out["branches"]))

overview, incident, recover, audit, evaluation = st.tabs(
    ["Overview", "Investigation", "Recovery", "Audit history", "Evaluation"]
)
with overview:
    st.subheader("Pipeline status by branch")
    counts = pd.DataFrame(out["branches"])[["branch_id", "expected", "actual", "status", "completeness"]]
    st.dataframe(counts.rename(columns={"branch_id": "Branch", "expected": "Expected", "actual": "Ingested",
                                       "status": "Status", "completeness": "Completeness (%)"}),
                 width="stretch", hide_index=True)
    st.bar_chart(counts.set_index("branch_id")[["expected", "actual"]], x_label="Branch", y_label="Orders",
                 stack=False)

result_key = f"result-{scenario}"
with incident:
    st.subheader(TITLES[scenario])
    goal = st.text_area("Operator goal", value=GOALS[scenario], key=f"goal-{scenario}", max_chars=600)
    if st.button("Start Investigation", type="primary"):
        try:
            model = live_model() if model_mode == "Live model" else ScriptedModel(TASKS[scenario])
            with st.spinner("Investigating pipeline evidence…"):
                st.session_state[result_key] = run_investigation(
                    pipeline, Runbooks(pipeline.root, retrieval), model, goal, transport=transport,
                    variant=variant, operator=operator, conversation=st.session_state[context_key],
                )
        except Exception as exc:
            st.error(f"Investigation could not start ({type(exc).__name__}). Check transport and provider settings.")
    result = st.session_state.get(result_key)
    if result:
        st.markdown("#### Findings")
        st.write(result["summary"])
        st.caption(f"{result['status']} · {result['stop_reason']} · {result['duration_ms']:.0f} ms")
        if result.get("missing_columns"):
            st.write("Missing columns", result["missing_columns"])
        if result.get("conflicting_duplicates") or result.get("identical_duplicates"):
            st.write("Identical duplicates", result["identical_duplicates"])
            st.write("Conflicting duplicates", result["conflicting_duplicates"])
        if result.get("trace_url"):
            st.link_button("Open LangSmith trace", result["trace_url"])
        for hit in result.get("runbook", []):
            st.text(f"{hit['id']} · {hit['section']} · {hit['score']:.3f}")
            st.write(hit["text"])
        for issue in [*result["issues"], *result.get("tool_errors", [])]:
            st.warning(issue)
        if result["plan"]:
            with st.expander("Validated plan"):
                st.json(result["plan"])
        for index, event in enumerate(result["events"], 1):
            with st.expander(f"{index}. {event['tool']} · {event['duration_ms']:.0f} ms"):
                st.json(event)

with recover:
    st.subheader("Operator approval")
    proposals = {}
    for row in reversed(pipeline.audit_history()):
        if row["event"] == "proposed":
            proposal_id = row["detail"]["id"]
            if proposal := pipeline.proposal(proposal_id):
                proposals[proposal_id] = proposal
    if proposals:
        choice = st.selectbox("Recovery proposal", list(reversed(proposals)), format_func=lambda key: (
            f"{proposals[key]['batch_id']} · {proposals[key]['status']} · {key[:8]}"
        ))
        proposal = proposals[choice]
        st.write(proposal["root_cause"])
        st.write(f"Expected impact · {proposal['expected_impact']:,} orders")
        with st.expander("Proposal evidence and risks", expanded=True):
            st.json(proposal)
        run_key = f"execution-{scenario}"
        perform = False
        if proposal["status"] == "pending":
            approve, reject = st.columns(2)
            if approve.button("Approve", type="primary", disabled=not enabled):
                decision = pipeline.decide(choice, operator, "approve")
                if isinstance(decision, str):
                    st.error(decision)
                else:
                    perform = True
            if reject.button("Reject"):
                pipeline.decide(choice, operator, "reject")
                st.rerun()
            with st.expander("Edit proposal review note"):
                note = st.text_area("Updated operator note", max_chars=200, key=f"note-{choice}")
                if st.button("Validate edited proposal", disabled=not note.strip()):
                    revised = pipeline.propose(proposal["incident"], proposal["batch_id"],
                                               proposal["evidence"], goal=proposal["goal"], note=scrub(note))
                    if isinstance(revised, str):
                        st.error(revised)
                    else:
                        pipeline.decide(choice, operator, "edit")
                        st.rerun()
        elif proposal["status"] in ("approved", "completed"):
            perform = st.button("Retry approved operation" if proposal["status"] == "completed"
                                else "Resume approved operation", disabled=not enabled)
        if perform:
            before = out["actual"]
            execution = execute_and_verify(pipeline, choice, operator)
            execution.update(before=before, after=pipeline.get_pipeline_status("all")["actual"],
                             proposal_id=choice)
            st.session_state[run_key] = execution
            save_trace(pipeline, choice + "-recovery", execution)
            st.rerun()
        execution = st.session_state.get(run_key)
        if execution and execution["proposal_id"] == choice:
            st.subheader("Execution and independent verification")
            st.write(f"Order count · {execution['before']:,} → {execution['after']:,}")
            st.json(execution)
    else:
        st.info("Run an investigation to see whether it supports a recovery proposal.")

with audit:
    st.subheader("Incident and recovery history")
    history = pipeline.audit_history()
    if not history:
        st.info("No incident activity recorded for this scenario.")
    for row in history:
        with st.expander(f"{row['timestamp'][:19]} UTC · {row['event']}"):
            st.json(row)

with evaluation:
    st.subheader("Saved evaluation results")
    found = False
    for filename in ("offline.json", "live.json", "live_followup.json", "retrieval.json", "regression.json"):
        path = RESULTS / filename
        if path.exists():
            found = True
            report = json.loads(path.read_text(encoding="utf-8"))
            with st.expander(report.get("mode", filename), expanded=filename == "offline.json"):
                st.json(report)
    if not found:
        st.info("No evaluation results have been saved yet.")
