import concurrent.futures
import hashlib
import json
import sqlite3
from contextlib import closing

import pytest

from agent.course_memory import ConversationMemory
from agent.workflow import Investigation, Limits, Preferences, execute_and_verify, investigate, verify_draft
from failure_suite import failure_suite
from fixtures import MockTools, ScriptedModel, SHARJAH, STATUS, task_answer
from pipeline import Pipeline, SCHEMA
from runbooks import Runbooks


@pytest.fixture
def pipeline(tmp_path, monkeypatch):
    monkeypatch.setenv("RECOVERY_WRITES_ENABLED", "true")
    system = Pipeline(tmp_path)
    system.initialize()
    return system


def create_proposal(pipeline):
    runbooks = Runbooks(pipeline.root, "lexical")
    output = investigate(pipeline, runbooks, ScriptedModel(), "Investigate missing Sharjah batch.")
    assert output["status"] == "confirmed", output
    assert output["proposal"]
    return output["proposal"]


def approved(pipeline):
    proposal = create_proposal(pipeline)
    assert pipeline.decide(proposal["id"], "rahul", "approve")["status"] == "approved"
    return proposal["id"]


def csv_path(pipeline):
    return next(pipeline.sources.glob("SHJ-*.csv"))


def count(pipeline):
    return pipeline.get_pipeline_status("all")["actual"]


def test_true_sqlite_recovery_and_restart(pipeline):
    key = approved(pipeline)
    assert count(pipeline) == 2000
    with pipeline.connect() as conn:
        original = list(map(tuple, conn.execute("SELECT * FROM orders ORDER BY order_id")))
    result = execute_and_verify(pipeline, key, "rahul")
    assert result["status"] == "verified"
    assert result["recovery"]["inserted"] == 1000
    verification = result["verification"]
    assert verification["duplicate_count"] == 0 and not verification["missing_ids"]
    assert verification["source_total_fils"] == verification["database_total_fils"]
    restarted = Pipeline(pipeline.root.parent)
    restarted.initialize()
    assert count(restarted) == 3000
    retry = execute_and_verify(restarted, key, "rahul")["recovery"]
    assert (retry["inserted"], retry["transaction"]) == (0, "already_committed")
    with restarted.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM recoveries").fetchone()[0] == 1
        assert list(map(tuple, conn.execute("SELECT * FROM orders WHERE batch_id != ? ORDER BY order_id", (SHARJAH,)))) == original


def test_concurrent_retries_share_one_receipt(pipeline):
    key = approved(pipeline)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: pipeline.replay_batch(SHARJAH, proposal_id=key, operator="rahul"), range(2)))
    assert sorted(item["inserted"] for item in results) == [0, 1000]
    assert count(pipeline) == 3000


@pytest.mark.parametrize("mode", ["no-token", "wrong-operator", "wrong-batch", "rejected", "expired", "killed"])
def test_approval_boundary(pipeline, mode, monkeypatch):
    proposal = create_proposal(pipeline)
    key = proposal["id"]
    if mode == "rejected":
        pipeline.decide(key, "rahul", "reject")
    elif mode != "no-token":
        pipeline.decide(key, "rahul", "approve")
    if mode == "expired":
        with pipeline.connect(write=True) as conn:
            conn.execute("UPDATE proposals SET expires=? WHERE id=?", ("2001-01-01T00:00:00+00:00", key))
    if mode == "killed":
        monkeypatch.setenv("RECOVERY_WRITES_ENABLED", "false")
    batch = "DXB-20261201" if mode == "wrong-batch" else SHARJAH
    result = pipeline.replay_batch(batch, proposal_id=key if mode != "no-token" else None,
                                   operator="other" if mode == "wrong-operator" else "rahul")
    assert result.startswith("error:") and count(pipeline) == 2000
    assert any(event["event"] == "replay_blocked" for event in pipeline.audit_history())


def test_revised_proposal_requires_separate_approval(pipeline):
    original = create_proposal(pipeline)
    new = pipeline.propose(original["incident"], SHARJAH, original["evidence"], note="Review revised wording.")
    assert new["id"] != original["id"]
    assert pipeline.decide(original["id"], "rahul", "edit")["status"] == "superseded"
    assert pipeline.replay_batch(SHARJAH, proposal_id=new["id"], operator="rahul").startswith("error:")
    assert count(pipeline) == 2000


def test_source_change_after_proposal(pipeline):
    key = approved(pipeline)
    path = csv_path(pipeline)
    path.write_bytes(path.read_bytes().replace(b"SKU-", b"SKU-X", 1))
    result = pipeline.replay_batch(SHARJAH, proposal_id=key, operator="rahul")
    assert "source changed" in result and count(pipeline) == 2000


def test_source_change_between_inspection_and_proposal(pipeline):
    evidence = dict(task_answer("G2"), source_checksum=pipeline.inspect_source_batch(SHARJAH)["checksum"])
    path = csv_path(pipeline)
    path.write_bytes(path.read_bytes().replace(b"SKU-", b"SKU-X", 1))
    assert "source changed" in pipeline.propose("new-incident", SHARJAH, evidence)


def test_transaction_rolls_back_when_receipt_write_fails(pipeline):
    key = approved(pipeline)
    with pipeline.connect(write=True) as conn:
        conn.execute("CREATE TRIGGER block_receipt BEFORE INSERT ON recoveries "
                     "BEGIN SELECT RAISE(ABORT, 'simulated journal outage'); END")
    assert pipeline.replay_batch(SHARJAH, proposal_id=key, operator="rahul").startswith("error:")
    assert count(pipeline) == 2000
    with pipeline.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM recoveries").fetchone()[0] == 0


def test_conflict_does_not_overwrite_existing_rows(pipeline):
    key = approved(pipeline)
    with pipeline.connect(write=True) as conn:
        _, orders = pipeline.source(pipeline.manifest(conn, SHARJAH))
        row = list(next(iter(orders.values())))
        row[5] += 1
        row[7] = row[5] * row[6]
        conn.execute("INSERT INTO orders VALUES (?,?,?,?,?,?,?,?,?)", row)
    result = pipeline.replay_batch(SHARJAH, proposal_id=key, operator="rahul")
    assert result["conflicts"] == 1 and result["inserted"] == 0
    assert count(pipeline) == 2001
    with pipeline.connect() as conn:
        assert tuple(conn.execute("SELECT * FROM orders WHERE order_id=?", (row[0],)).fetchone()) == tuple(row)


def test_missing_source_and_database(pipeline):
    csv_path(pipeline).unlink()
    assert pipeline.inspect_source_batch(SHARJAH).startswith("error:")
    missing = Pipeline(pipeline.root.parent / "unavailable")
    assert missing.get_pipeline_status("all").startswith("error:")


def test_invalid_csv_returns_safe_error(pipeline):
    csv_path(pipeline).write_text('order_id,batch_id\n"unclosed quoted value', encoding="utf-8")
    assert pipeline.inspect_source_batch(SHARJAH) == "error: malformed CSV source"
    assert pipeline.verify_recovery(SHARJAH) == "error: malformed CSV source"
    assert count(pipeline) == 2000


def test_reset_rejects_non_demo_database(tmp_path):
    pipeline = Pipeline(tmp_path)
    pipeline.root.mkdir()
    with closing(sqlite3.connect(pipeline.database)) as conn, conn:
        conn.executescript(SCHEMA)
        conn.execute("INSERT INTO manifest VALUES ('EXTERNAL','Example','example.csv',1,'2026-01-01','OK','external reporting job')")
    before = hashlib.sha256(pipeline.database.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="outside the synthetic demo"):
        pipeline.initialize(reset=True)
    assert hashlib.sha256(pipeline.database.read_bytes()).hexdigest() == before


def test_bad_schema_and_duplicate_scenarios(pipeline):
    invalid = Pipeline(pipeline.root.parent, "schema")
    invalid.initialize()
    assert invalid.inspect_source_batch(SHARJAH)["missing_columns"] == ["unit_price"]
    duplicate = Pipeline(pipeline.root.parent, "duplicates")
    duplicate.initialize()
    evidence = duplicate.inspect_source_batch(SHARJAH)
    assert len(evidence["identical_duplicates"]) == len(evidence["conflicting_duplicates"]) == 1
    assert count(duplicate) == count(invalid) == 2000
    healthy = Pipeline(pipeline.root.parent, "healthy")
    healthy.initialize()
    assert count(healthy) == 3000


def test_pref_scope_expiry_and_forget(pipeline):
    owner = Preferences(pipeline, "rahul")
    assert owner.remember("brief")["confirmed"]
    assert Preferences(pipeline, "rahul").recall() == "brief"
    assert Preferences(pipeline, "other").recall() is None
    assert owner.remember("detailed")["value"] == "detailed"
    owner.store.remember("report_detail", "brief", expires="2000-01-01")
    assert owner.recall() == "detailed"
    assert owner.forget() > 0
    assert Preferences(pipeline, "rahul").recall() is None
    with pytest.raises(ValueError):
        owner.remember("secret")


def test_short_term_memory(pipeline):
    memory = ConversationMemory(max_turns=1)
    for branch in ("Dubai", "Dubai"):
        result = investigate(pipeline, Runbooks(pipeline.root, "lexical"), ScriptedModel("G1"),
                             f"Report ingestion status for {branch}.", conversation=memory)
        assert result["status"] == "confirmed"
    assert len(memory.turns) == 1


@pytest.mark.parametrize("budget,stop", [
    (Limits(tools=1), "tool_budget"),
    (Limits(seconds=0), "time_budget"),
    (Limits(steps_per_phase=1), "step_budget"),
])
def test_execution_budgets(pipeline, budget, stop):
    result = investigate(pipeline, Runbooks(pipeline.root, "lexical"), ScriptedModel(),
                         "Investigate missing Sharjah batch.", variant="A", limits=budget)
    assert result["stop_reason"] == stop and not result["proposal"]
    assert count(pipeline) == 2000


@pytest.mark.parametrize("task,scenario", [
    ("G2", "missing"), ("G3", "schema"), ("duplicates", "duplicates"), ("healthy", "healthy"),
])
def test_mock_only_phase_checks_agent_registration(task, scenario):
    mock = MockTools(scenario)
    names = ("get_pipeline_status", "read_ingestion_logs", "inspect_source_batch", "search_runbook",
             "replay_batch", "verify_recovery")
    agent = Investigation({name: getattr(mock, name) for name in names}, ScriptedModel(task), scenario)
    assert "replay_batch" not in agent.functions
    draft = json.loads(agent.run("Find the missing batch."))
    assert verify_draft(draft, agent.events) == []


def test_failure_suite_covers_all_tools(pipeline, tmp_path):
    rows = failure_suite(tmp_path / "failure")
    assert len(rows) == 24 and all(row["passed"] for row in rows), rows


def test_provider_retries_one_rejected_tool_request(pipeline):
    class RejectedToolCall(Exception):
        body = {"error": {"code": "tool_use_failed"}}

    class RetryModel(ScriptedModel):
        attempted = 0

        def chat(self, messages, tools=None):
            self.attempted += 1
            if self.attempted == 2:
                raise RejectedToolCall
            if self.attempted == 3:
                assert "exact required parameter" in messages[0]["content"]
            return super().chat(messages, tools)

    model = RetryModel()
    result = investigate(pipeline, Runbooks(pipeline.root, "lexical"), model,
                         "Investigate a missing Sharjah batch.")
    assert model.attempted == 6 and result["provider_retries"] == 1
    assert result["proposal"]["batch_id"] == SHARJAH and count(pipeline) == 2000


def test_provider_stops_if_retry_is_also_rejected(pipeline):
    class RejectedToolCall(Exception):
        body = {"error": {"code": "tool_use_failed"}}

    class RejectingModel(ScriptedModel):
        attempted = 0

        def chat(self, messages, tools=None):
            self.attempted += 1
            raise RejectedToolCall

    model = RejectingModel()
    result = investigate(pipeline, Runbooks(pipeline.root, "lexical"), model, "Investigate missing Sharjah batch.")
    assert (model.attempted, result["provider_retries"], result["status"]) == (2, 1, "unverified")
    assert not result["proposal"] and count(pipeline) == 2000


def test_skill_routing_and_handoff(pipeline):
    runbooks = Runbooks(pipeline.root, "lexical")
    missing = investigate(pipeline, runbooks, ScriptedModel(), "Investigate missing Sharjah batch.")
    assert missing["skill"] == "missing-batch" and missing["proposal"]["status"] == "pending"
    irrelevant = investigate(pipeline, runbooks, ScriptedModel(), "Play a game")
    assert irrelevant["skill"] is None and irrelevant["stop_reason"] == "input_blocked"
    for scenario, fixture, skill, goal in (
        ("duplicates", "duplicates", "duplicate-investigation", "Investigate duplicate batch identifiers."),
        ("schema", "G3", "schema-mismatch", "Investigate schema mismatch in batch SHJ-20261201."),
    ):
        branch = Pipeline(pipeline.root.parent, scenario)
        branch.initialize()
        held = investigate(branch, runbooks, ScriptedModel(fixture), goal)
        assert held["skill"] == skill and not held["proposal"] and held["summary"].startswith("Hold")
