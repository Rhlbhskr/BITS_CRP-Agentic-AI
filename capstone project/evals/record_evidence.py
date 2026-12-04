"""Record reproducible evidence from the synthetic incident and approval guard."""
import argparse
import contextlib
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

from agent.workflow import execute_and_verify, investigate
from diagnostics import McpDiagnostics
from failure_suite import failure_suite
from fixtures import SHARJAH, ScriptedModel
from pipeline import SCHEMA, Pipeline
from runbooks import Runbooks
from runtime import run_investigation

ROOT = Path(__file__).resolve().parents[1]


def save(name, value):
    (ROOT / "evidence" / name).write_text(json.dumps(value, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def reset_probe(root):
    pipeline = Pipeline(root)
    pipeline.root.mkdir(parents=True)
    conn = sqlite3.connect(pipeline.database)
    try:
        conn.executescript(SCHEMA)
        conn.execute("INSERT INTO manifest VALUES ('EXTERNAL','Example','example.csv',1,'2026-01-01','OK','external reporting job')")
        conn.commit()
        original = hashlib.sha256(pipeline.database.read_bytes()).hexdigest()
        try:
            pipeline.initialize(reset=True)
            blocked = False
        except ValueError as exc:
            blocked = "outside the synthetic demo" in str(exc)
        current = hashlib.sha256(pipeline.database.read_bytes()).hexdigest()
        retained = conn.execute("SELECT COUNT(*) FROM manifest WHERE batch_id='EXTERNAL'").fetchone()[0]
    finally:
        conn.close()
    return {"probe": "Reset a database that lacks a synthetic application identifier",
            "blocked": blocked, "database_changed": original != current, "existing_manifest_row_retained": retained == 1}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mcp", action="store_true")
    args = parser.parse_args()
    os.environ["RECOVERY_WRITES_ENABLED"] = "true"
    with tempfile.TemporaryDirectory() as temporary, contextlib.redirect_stdout(sys.stderr):
        directory = Path(temporary)
        pipeline = Pipeline(directory / "proof")
        pipeline.initialize()
        runbooks = Runbooks(pipeline.root, "lexical")
        before = pipeline.get_pipeline_status("all")
        blocked = pipeline.replay_batch(SHARJAH)
        after_block = pipeline.get_pipeline_status("all")
        event = next(row for row in pipeline.audit_history() if row["event"] == "replay_blocked")
        assert "human approval" in blocked and after_block["actual"] == before["actual"] == 2000
        save("s21/gate_proof.txt", dict(denied=blocked, before=before["actual"], after=after_block["actual"], audit=event))
        result = run_investigation(pipeline, runbooks, ScriptedModel(),
                                   "Investigate missing Sharjah source batch.",
                                   transport="mcp" if args.mcp else "local")
        if args.mcp:
            with McpDiagnostics(pipeline.root.parent, pipeline.scenario) as mcp:
                save("s20/mcp_discovery.json", {"server": mcp.name, "tools": mcp.schemas,
                                              "trace": [e for e in result["events"] if e["mcp_server"]]})
        proposal = result["proposal"]
        assert proposal
        gate = pipeline.decide(proposal["id"], "demo-operator", "approve")
        recovered = execute_and_verify(pipeline, proposal["id"], "demo-operator")
        restarted = Pipeline(pipeline.root.parent)
        retry = execute_and_verify(restarted, proposal["id"], "demo-operator")["recovery"]
        after = pipeline.get_pipeline_status("all")
        assert recovered["status"] == "verified" and recovered["recovery"]["inserted"] == 1000
        assert after["actual"] == 3000 and retry["inserted"] == 0
        save("s20/run_proof.txt", dict(mode="scripted model with real infrastructure",
                                      before=before["actual"], after=after["actual"], approval=gate,
                                      summary=result["summary"], evidence_ids=result["evidence_ids"], citations=result["citations"],
                                      execution=recovered["recovery"], verification=recovered["verification"], retry=retry))
        save("s20/local_trace.json", dict(investigation=result, recovery=recovered))
        probes = reset_probe(directory / "reset")
        assert probes["blocked"] and not probes["database_changed"]
        save("s20/reset_after.txt", probes)
        skills = [dict(scenario="missing", skill=result["skill"], approval=proposal["status"])]
        unsupported = investigate(pipeline, runbooks, ScriptedModel(), "Describe vacation destinations.")
        skills.append(dict(scenario="unsupported", skill=unsupported["skill"], stop=unsupported["stop_reason"]))
        for scenario, task, goal in (
            ("duplicates", "duplicates", "Investigate duplicate batch records."),
            ("schema", "G3", "Investigate a schema mismatch in batch SHJ-20261201."),
        ):
            other = Pipeline(directory / "skills", scenario)
            other.initialize()
            output = investigate(other, runbooks, ScriptedModel(task), goal)
            skills.append(dict(scenario=scenario, skill=output["skill"], summary=output["summary"],
                               write_proposed=bool(output["proposal"]), citation=output["citations"]))
        assert all(s["skill"] for s in (skills[0], *skills[2:]))
        assert not skills[1]["skill"] and all(not s["write_proposed"] for s in skills[2:])
        save("s20/skills_test.txt", skills)
        rows = failure_suite(directory / "failures")
        assert all(row["passed"] for row in rows)
        save("s20/tool_failures.json", rows)
    print("Recorded recovery, approvals, skills, and dependency failure evidence.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
