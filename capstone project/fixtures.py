"""Scripted model responses and fake domain data for credential-free tests."""
import json
from collections import deque

from pipeline import BRANCHES, FIELDS, batch_for, tool
from utils.llm_client import ChatResult, ToolCall

SHARJAH = batch_for("Sharjah")
DUBAI = batch_for("Dubai")
STATUS = "get_pipeline_status"
LOGS = "read_ingestion_logs"
SOURCE = "inspect_source_batch"
SEARCH = "search_runbook"


def task_calls(task):
    missing = [(STATUS, "branch_id", "all"), (LOGS, "batch_id", SHARJAH),
               (SOURCE, "batch_id", SHARJAH),
               (SEARCH, "query", "missing batch failed importer ingestion timeout before database transaction replay")]
    return {
        "G1": [(STATUS, "branch_id", "Dubai")],
        "G2": missing,
        "G3": [(SOURCE, "batch_id", SHARJAH), (SEARCH, "query", "schema mismatch missing required columns CSV header")],
        "G4": missing,
        "G5": [(SOURCE, "batch_id", "UNKNOWN")],
        "duplicates": [(SOURCE, "batch_id", SHARJAH),
                       (SEARCH, "query", "duplicate order identifiers identical conflicting duplicates")],
        "healthy": [(STATUS, "branch_id", "all")],
    }[task]


def task_answer(task):
    if task == "G1":
        return dict(status="healthy", batch_id=DUBAI, evidence=[f"STATUS:{DUBAI}"], citations=[])
    if task in ("G2", "G4"):
        return dict(status="propose", batch_id=SHARJAH,
                    evidence=[f"STATUS:{SHARJAH}", f"LOG:{SHARJAH}", f"SOURCE:{SHARJAH}"], citations=["RB-001"])
    if task in ("G3", "duplicates"):
        return dict(status="hold", batch_id=SHARJAH, evidence=[f"SOURCE:{SHARJAH}"],
                    citations=["RB-003" if task == "G3" else "RB-002"])
    if task == "healthy":
        return dict(status="healthy", batch_id=None, evidence=["STATUS:all"], citations=[])
    return dict(status="unknown", batch_id=None, evidence=[], citations=[])


class ScriptedModel:
    """A deterministic test double. The live model is always the course LLMClient."""
    def __init__(self, task="G2", calls=None, draft=None, critic=None):
        self.calls = deque(task_calls(task) if calls is None else calls)
        self.draft = task_answer(task) if draft is None else draft
        self.critic = critic or {"verdict": "CONFIRM", "issues": []}
        self.steps = list(self.calls)

    def chat(self, messages, tools=None):
        if not self.calls:
            return ChatResult(json.dumps(self.draft), [], None)
        name, field, value = self.calls.popleft()
        call = ToolCall(f"fixture-{len(self.calls)}", name, {field: value})
        raw = {"role": "assistant", "content": None, "tool_calls": [{
            "id": call.id, "type": "function", "function": {"name": name, "arguments": json.dumps(call.arguments)}
        }]}
        return ChatResult("", [call], raw)

    def get_completion(self, prompt, **_):
        if "You are the PLANNER" in prompt:
            return json.dumps({"steps": [{"task": f"Use {name} for evidence", "tool": name}
                                         for name, _, _ in self.steps[:6]]
                               or [{"task": "Report available evidence", "tool": None}]})
        if "strict reviewer" in prompt:
            return json.dumps(self.critic)
        return json.dumps(self.draft)


class MockTools:
    """Independent tool fixtures for the mock-first, no SQLite or HTTP stage."""
    def __init__(self, scenario="missing"):
        self.scenario = scenario

    @tool
    def get_pipeline_status(self, branch_id):
        if branch_id not in (*BRANCHES, "all"):
            return "error: unknown branch"
        missing = self.scenario != "healthy"
        rows = [dict(branch_id=branch, batch_id=batch_for(branch), expected=1000,
                     actual=0 if missing and branch == "Sharjah" else 1000,
                     status="incomplete" if missing and branch == "Sharjah" else "healthy",
                     evidence_id=f"STATUS:{batch_for(branch)}") for branch in BRANCHES]
        if branch_id == "all":
            return dict(branch_id="all", expected=3000, actual=2000 if missing else 3000,
                        status="incomplete" if missing else "healthy",
                        branches=rows, evidence_id="STATUS:all")
        return next(row for row in rows if row["branch_id"] == branch_id)

    @tool
    def read_ingestion_logs(self, batch_id):
        if batch_id != SHARJAH:
            return "error: unknown fixture batch"
        code = {"missing": "LOAD_TIMEOUT", "duplicates": "DUPLICATE_KEYS", "schema": "SCHEMA_MISMATCH",
                "healthy": "OK"}[self.scenario]
        return dict(batch_id=batch_id, error_code=code, evidence_id=f"LOG:{batch_id}")

    @tool
    def inspect_source_batch(self, batch_id):
        if batch_id != SHARJAH:
            return "error: unknown fixture batch"
        missing = ["unit_price"] if self.scenario == "schema" else []
        duplicate = [f"{SHARJAH}-0001"] if self.scenario == "duplicates" else []
        return dict(batch_id=batch_id, source_count=1000, missing_columns=missing,
                    actual_columns=[field for field in FIELDS if field not in missing],
                    duplicate_identifiers=duplicate, invalid_records=0, evidence_id=f"SOURCE:{batch_id}")

    @tool
    def search_runbook(self, query):
        if not isinstance(query, str) or not query.strip():
            return "error: query required"
        code, section, text = {
            "duplicates": ("RB-002", "Compare repeated order IDs", "Hold and escalate conflicting duplicates."),
            "schema": ("RB-003", "Validate CSV headers", "Hold a batch when a required column is missing."),
        }.get(self.scenario, ("RB-001", "Replay", "Replay needs approval."))
        return {"passages": [{"id": code, "section": section, "text": text,
                              "score": 1.0, "evidence_id": f"{code}:{section}"}]}

    @tool
    def replay_batch(self, batch_id):
        return "error: fixture writes require the trusted executor"

    @tool
    def verify_recovery(self, batch_id):
        if batch_id != SHARJAH:
            return "error: unknown fixture batch"
        return dict(expected=1000, actual=0, status="unverified", evidence_id=f"VERIFY:{batch_id}")
