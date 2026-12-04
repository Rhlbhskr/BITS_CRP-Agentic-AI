"""Synthetic pipeline, source validation and approval-bound recovery."""
import csv
import hashlib
import io
import json
import os
import random
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from functools import wraps
from pathlib import Path

SCENARIOS = ("missing", "duplicates", "schema", "healthy")
BRANCHES = ("Dubai", "Abu Dhabi", "Sharjah")
DATE = "2026-12-01"
BRANCH_CODES = ("DXB", "AUH", "SHJ")
FIELDS = (
    "order_id", "branch_id", "batch_id", "order_date", "product_id",
    "quantity", "unit_price", "total_amount", "currency",
)
EXPECTED = 1000
APPLICATION_ID = 0x50495243
SCHEMA = """
CREATE TABLE IF NOT EXISTS manifest (
    batch_id TEXT PRIMARY KEY, branch TEXT UNIQUE NOT NULL, source_file TEXT NOT NULL,
    expected INTEGER NOT NULL, timestamp TEXT NOT NULL, code TEXT NOT NULL, message TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY, branch_id TEXT NOT NULL, batch_id TEXT NOT NULL REFERENCES manifest,
    order_date TEXT NOT NULL, product_id TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity > 0),
    unit_price INTEGER NOT NULL CHECK(unit_price > 0),
    total_amount INTEGER NOT NULL CHECK(total_amount = quantity * unit_price),
    currency TEXT NOT NULL CHECK(currency = 'AED')
);
CREATE INDEX IF NOT EXISTS orders_by_batch ON orders(batch_id);
CREATE TABLE IF NOT EXISTS proposals (
    id TEXT PRIMARY KEY, incident TEXT NOT NULL, batch_id TEXT NOT NULL REFERENCES manifest,
    action TEXT NOT NULL CHECK(action = 'replay_batch'),
    checksum TEXT NOT NULL, operator TEXT, status TEXT NOT NULL DEFAULT 'pending',
    created TEXT NOT NULL, expires TEXT, evidence TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS recoveries (
    proposal_id TEXT PRIMARY KEY REFERENCES proposals, result TEXT NOT NULL, at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, incident TEXT, event TEXT NOT NULL, detail TEXT NOT NULL
);
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def argument(value, name, limit=300):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= limit:
        raise ValueError(f"{name} must be a non-empty string up to {limit} characters")
    return value.strip()


def tool(function):
    @wraps(function)
    def safe(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except (TypeError, ValueError) as exc:
            # Values in user input and CSV cells need never appear in a tool error.
            return f"error: {exc}" if isinstance(exc, ValueError) else "error: invalid tool arguments"
        except Exception as exc:
            return f"error: {function.__name__} unavailable ({type(exc).__name__})"

    return safe


def batch_for(branch):
    return f"{BRANCH_CODES[BRANCHES.index(branch)]}-{DATE.replace('-', '')}"


class Pipeline:
    def __init__(self, root, scenario="missing"):
        if scenario not in SCENARIOS:
            raise ValueError("unknown scenario")
        self.scenario = scenario
        self.root = (Path(root).resolve() / scenario)
        self.database = self.root / "reporting.sqlite3"
        self.sources = self.root / "source"
        self.manifest_file = self.root / "manifest.json"

    @contextmanager
    def connect(self, *, write=False, create=False):
        if not create and not self.database.is_file():
            raise OSError("database is unavailable")
        uri = self.database.as_uri() + ("?mode=rwc" if create else "?mode=rw" if write else "?mode=ro")
        conn = sqlite3.connect(uri, uri=True, timeout=3)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            if write:
                conn.execute("BEGIN IMMEDIATE")
            yield conn
            if write:
                conn.commit()
        except BaseException:
            if write:
                conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self, *, reset=False):
        exists = self.database.is_file()
        if exists:
            with self.connect() as conn:
                if conn.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID:
                    raise ValueError("refusing to initialize a database outside the synthetic demo")
                if not reset and conn.execute("SELECT COUNT(*) FROM manifest").fetchone()[0] == 3:
                    return
        self.sources.mkdir(parents=True, exist_ok=True)
        if not exists:
            with self.connect(create=True) as conn:
                conn.executescript(f"PRAGMA application_id = {APPLICATION_ID};\n" + SCHEMA)
        manifest = []
        with self.connect(write=True) as conn:
            for table in ("recoveries", "proposals", "audit", "orders", "manifest"):
                conn.execute(f"DELETE FROM {table}")
            for offset, branch in enumerate(BRANCHES):
                rng = random.Random(2026 + offset)
                batch = batch_for(branch)
                rows = []
                for i in range(1, EXPECTED + 1):
                    price = rng.randrange(250, 59000)
                    quantity = rng.randrange(1, 8)
                    rows.append((f"{batch}-{i:04d}", branch, batch, DATE,
                                 f"SKU-{rng.randrange(1, 101):03d}", quantity, price,
                                 quantity * price, "AED"))
                code, message = "OK", "Batch committed."
                columns = FIELDS
                if branch == "Sharjah" and self.scenario != "healthy":
                    code, message = {
                        "missing": ("LOAD_TIMEOUT", "The importer timed out before opening the database transaction."),
                        "duplicates": ("DUPLICATE_KEYS", "The import was held because source identifiers repeated."),
                        "schema": ("SCHEMA_MISMATCH", "CSV header validation failed before ingestion."),
                    }[self.scenario]
                    if self.scenario == "duplicates":
                        changed = list(rows[1])
                        changed[5] += 1
                        changed[7] = changed[5] * changed[6]
                        rows = rows[:-2] + [rows[0], tuple(changed)]
                    if self.scenario == "schema":
                        columns = tuple("price" if name == "unit_price" else name for name in FIELDS)
                file = f"{batch}.csv"
                with (self.sources / file).open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(columns)
                    writer.writerows(rows)
                timestamp = f"{DATE}T04:00:00+00:00"
                conn.execute("INSERT INTO manifest VALUES (?, ?, ?, ?, ?, ?, ?)",
                             (batch, branch, file, EXPECTED, timestamp, code, message))
                if code == "OK":
                    conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
                manifest.append(dict(batch_id=batch, branch=branch, expected=EXPECTED,
                                     source=f"source/{file}", timestamp=timestamp, code=code))
        self.manifest_file.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    def manifest(self, conn, batch_id):
        batch_id = argument(batch_id, "batch_id", 50)
        row = conn.execute("SELECT * FROM manifest WHERE batch_id = ?", (batch_id,)).fetchone()
        if row is None:
            raise ValueError("unknown batch identifier")
        return row

    @tool
    def get_pipeline_status(self, branch_id: str):
        branch = argument(branch_id, "branch_id", 30).casefold()
        if branch not in {"all", *(b.casefold() for b in BRANCHES)}:
            raise ValueError("branch_id must be Dubai, Abu Dhabi, Sharjah or all")
        with self.connect() as conn:
            rows = conn.execute("""
                SELECT m.batch_id, m.branch AS branch_id, m.expected, COUNT(o.order_id) AS actual
                FROM manifest m LEFT JOIN orders o ON m.batch_id = o.batch_id
                WHERE ? = 'all' OR lower(m.branch) = ? GROUP BY m.batch_id ORDER BY m.branch
            """, (branch, branch)).fetchall()
        if not rows:
            raise ValueError("pipeline status unavailable")
        results = [
            dict(row, completeness=round(row["actual"] * 100 / row["expected"], 2),
                 status="healthy" if row["expected"] == row["actual"] else "incomplete",
                 evidence_id=f"STATUS:{row['batch_id']}")
            for row in rows
        ]
        if branch != "all":
            return results[0]
        expected, actual = sum(r["expected"] for r in results), sum(r["actual"] for r in results)
        return dict(branch_id="all", expected=expected, actual=actual,
                    completeness=round(actual * 100 / expected, 2), branches=results,
                    status="healthy" if expected == actual else "incomplete", evidence_id="STATUS:all")

    @tool
    def read_ingestion_logs(self, batch_id: str):
        with self.connect() as conn:
            row = self.manifest(conn, batch_id)
        return dict(batch_id=row["batch_id"], timestamp=row["timestamp"], error_code=row["code"],
                    message=row["message"], status="committed" if row["code"] == "OK" else "failed",
                    evidence_id=f"LOG:{row['batch_id']}")

    def source(self, row):
        path = (self.sources / row["source_file"]).resolve()
        if path.parent != self.sources.resolve():
            raise ValueError("source location is outside the manifest directory")
        if not path.is_file():
            raise ValueError("source file is unavailable")
        with path.open("rb") as stream:
            raw = stream.read(3_000_001)
        if len(raw) > 3_000_000:
            raise ValueError("source file exceeds the inspection limit")
        try:
            reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
            columns = reader.fieldnames or []
            missing = sorted(set(FIELDS) - set(columns))
            repeated_columns = len(set(columns)) != len(columns)
            count, invalid = 0, 0
            orders, identical, conflicting = {}, set(), set()
            for record in reader:
                count += 1
                if missing or repeated_columns:
                    continue
                try:
                    if None in record or any(record[name] is None for name in FIELDS):
                        raise ValueError
                    order = tuple(int(record[name]) if name in ("quantity", "unit_price", "total_amount")
                                  else record[name] for name in FIELDS)
                    if (not order[0].startswith(row["batch_id"] + "-") or len(order[0]) > 50
                            or order[1] != row["branch"] or order[2] != row["batch_id"]
                            or order[3] != DATE or not order[4].startswith("SKU-") or order[8] != "AED"
                            or not 1 <= order[5] <= 1000 or not 1 <= order[6] <= 1_000_000_000
                            or order[7] != order[5] * order[6]):
                        raise ValueError
                except (TypeError, ValueError):
                    invalid += 1
                    continue
                if order[0] in orders:
                    (identical if order == orders[order[0]] else conflicting).add(order[0])
                else:
                    orders[order[0]] = order
        except (UnicodeError, csv.Error):
            raise ValueError("malformed CSV source") from None
        return dict(batch_id=row["batch_id"], source_available=True, source_count=count,
                    required_columns=list(FIELDS), actual_columns=columns, missing_columns=missing,
                    repeated_columns=repeated_columns, invalid_records=invalid,
                    identical_duplicates=sorted(identical), conflicting_duplicates=sorted(conflicting),
                    duplicate_identifiers=sorted(identical | conflicting),
                    checksum=hashlib.sha256(raw).hexdigest(), evidence_id=f"SOURCE:{row['batch_id']}"), orders

    @tool
    def inspect_source_batch(self, batch_id: str):
        with self.connect() as conn:
            return self.source(self.manifest(conn, batch_id))[0]

    @staticmethod
    def eligible(details, orders, expected):
        return (len(orders) == expected and not any(
            details[key] for key in ("missing_columns", "repeated_columns", "invalid_records", "conflicting_duplicates")
        ))

    def audit(self, conn, event, detail, incident=None):
        conn.execute("INSERT INTO audit(timestamp,incident,event,detail) VALUES (?, ?, ?, ?)",
                     (now(), incident, event, json.dumps(detail, ensure_ascii=True)))

    def audit_history(self):
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM audit ORDER BY id DESC LIMIT 100").fetchall()
        return [dict(row, detail=json.loads(row["detail"])) for row in rows]

    def record(self, event, detail, incident=None):
        with self.connect(write=True) as conn:
            self.audit(conn, event, detail, incident)

    @tool
    def propose(self, incident, batch_id, evidence, *, goal="", note=""):
        incident = argument(incident, "incident", 50)
        if not isinstance(evidence, dict) or "RB-001" not in evidence.get("citations", []):
            raise ValueError("failed-batch runbook evidence is required")
        with self.connect(write=True) as conn:
            row = self.manifest(conn, batch_id)
            details, orders = self.source(row)
            count = conn.execute("SELECT COUNT(*) FROM orders WHERE batch_id = ?", (batch_id,)).fetchone()[0]
            if count or row["code"] != "LOAD_TIMEOUT" or not self.eligible(details, orders, row["expected"]):
                raise ValueError("batch is outside the safe replay policy")
            if details["checksum"] != evidence.get("source_checksum"):
                raise ValueError("source changed after inspection")
            proposal = dict(id=uuid.uuid4().hex, incident=incident, batch_id=batch_id, action="replay_batch",
                            checksum=details["checksum"], expected_impact=row["expected"], status="pending",
                            root_cause="The importer timed out before its write transaction.", evidence=evidence,
                            goal=goal, review_note=note,
                            risks=["The source may change after review.", "Existing rows may conflict."])
            conn.execute("""
                INSERT INTO proposals(id,incident,batch_id,action,checksum,created,evidence)
                VALUES (?,?,?,?,?,?,?)
            """, (proposal["id"], incident, batch_id, "replay_batch", proposal["checksum"], now(), json.dumps(proposal)))
            self.audit(conn, "proposed", proposal, incident)
        return proposal

    @tool
    def decide(self, proposal_id, operator, decision):
        operator = argument(operator, "operator", 40)
        if decision not in ("approve", "reject", "edit"):
            raise ValueError("unsupported approval decision")
        with self.connect(write=True) as conn:
            row = conn.execute("SELECT * FROM proposals WHERE id = ?", (proposal_id,)).fetchone()
            if row is None or row["status"] != "pending":
                raise ValueError("a pending proposal is required")
            expires = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
            status = {"approve": "approved", "reject": "rejected", "edit": "superseded"}[decision]
            conn.execute("UPDATE proposals SET status=?, operator=?, expires=? WHERE id=?",
                         (status, operator, expires, proposal_id))
            self.audit(conn, status, dict(operator=operator, action=row["action"], batch_id=row["batch_id"],
                                         checksum=row["checksum"], proposal_id=proposal_id), row["incident"])
        return dict(status=status, proposal_id=proposal_id, operator=operator)

    def proposal(self, proposal_id):
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM proposals WHERE id = ?", (proposal_id,)).fetchone()
        return dict(json.loads(row["evidence"]), status=row["status"]) if row else None

    @tool
    def receipt(self, proposal_id):
        with self.connect() as conn:
            row = conn.execute("SELECT result FROM recoveries WHERE proposal_id = ?", (proposal_id,)).fetchone()
        return json.loads(row["result"]) if row else None

    @tool
    def replay_batch(self, batch_id: str, *, proposal_id=None, operator=None):
        batch_id = argument(batch_id, "batch_id", 50)
        rejection = None
        with self.connect(write=True) as conn:
            row = self.manifest(conn, batch_id)
            approval = conn.execute("SELECT * FROM proposals WHERE id = ?", (proposal_id,)).fetchone()
            incident = approval["incident"] if approval else None
            if os.getenv("RECOVERY_WRITES_ENABLED", "false").lower() != "true":
                rejection = "write kill switch is enabled"
            elif (approval is None or approval["batch_id"] != batch_id or approval["action"] != "replay_batch"
                  or not operator or approval["operator"] != operator
                  or approval["status"] not in ("approved", "completed")):
                rejection = "human approval required for this batch and operation"
            if rejection is None:
                # Check the receipt before allowing a retry. The receipt path never mutates business data.
                receipt = conn.execute("SELECT result FROM recoveries WHERE proposal_id = ?", (proposal_id,)).fetchone()
                if receipt:
                    original = json.loads(receipt["result"])
                    result = dict(original, inserted=0,
                                  identical_skipped=original["inserted"] + original["identical_skipped"],
                                  transaction="already_committed")
                    self.audit(conn, "safe_retry", result, incident)
                    return result
                if approval["status"] != "approved" or approval["expires"] <= now():
                    rejection = "approval expired or is unavailable"
                else:
                    try:
                        details, orders = self.source(row)
                    except (OSError, ValueError):
                        rejection = "source cannot be validated"
                    if rejection is None and details["checksum"] != approval["checksum"]:
                        rejection = "source changed after the proposal; investigate and approve again"
                    if rejection is None and not self.eligible(details, orders, row["expected"]):
                        rejection = "source failed validation"
            if rejection is None:
                missing, conflicts, identical = [], 0, 0
                for order in orders.values():
                    existing = conn.execute("SELECT * FROM orders WHERE order_id=?", (order[0],)).fetchone()
                    if existing is None:
                        missing.append(order)
                    elif tuple(existing) == order:
                        identical += 1
                    else:
                        conflicts += 1
                result = dict(batch_id=batch_id, inserted=0, identical_skipped=identical,
                              conflicts=conflicts, transaction="rolled_back", recovery_id=proposal_id)
                if conflicts:
                    self.audit(conn, "conflict_blocked", result, incident)
                    return result
                conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", missing)
                result.update(inserted=len(missing), transaction="committed")
                conn.execute("INSERT INTO recoveries VALUES (?, ?, ?)", (proposal_id, json.dumps(result), now()))
                conn.execute("UPDATE proposals SET status='completed' WHERE id=?", (proposal_id,))
                self.audit(conn, "recovered", result, incident)
                return result
            self.audit(conn, "replay_blocked", dict(batch_id=batch_id, reason=rejection), incident)
        return f"error: {rejection}"

    @tool
    def verify_recovery(self, batch_id: str):
        with self.connect() as conn:
            row = self.manifest(conn, batch_id)
            details, source = self.source(row)
            data = conn.execute("SELECT * FROM orders WHERE batch_id = ?", (batch_id,)).fetchall()
            existing = {order["order_id"]: tuple(order) for order in data}
        duplicates = len(data) - len(existing)
        missing = sorted(source.keys() - existing.keys())
        unexpected = sorted(existing.keys() - source.keys())
        mismatched = sorted(key for key in source.keys() & existing.keys() if source[key] != existing[key])
        source_total, database_total = sum(r[7] for r in source.values()), sum(r[7] for r in existing.values())
        confirmed = (self.eligible(details, source, row["expected"]) and len(existing) == row["expected"]
                     and not (missing or unexpected or mismatched or duplicates) and source_total == database_total)
        return dict(batch_id=batch_id, expected=row["expected"], actual=len(existing), missing_ids=missing,
                    unexpected_ids=unexpected, mismatched_ids=mismatched, duplicate_count=duplicates,
                    source_total_fils=source_total, database_total_fils=database_total,
                    status="verified" if confirmed else "unverified", evidence_id=f"VERIFY:{batch_id}")
