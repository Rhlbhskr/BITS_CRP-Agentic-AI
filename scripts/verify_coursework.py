"""Final offline regression/syntax checks and an index of genuine saved evidence."""
import ast
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]


def main():
    out=ROOT/"project"/"evidence"/"final_validation"
    out.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,PYTHONIOENCODING="utf-8")
    rows=[]
    for label,folder in (("week1","Week 1/tests"),("week2","Week 2/tests"),("project","project/tests")):
        result=subprocess.run([sys.executable,"-m","unittest","discover","-s",str(ROOT/folder),"-v"],
                              cwd=ROOT,env=env,capture_output=True,text=True,encoding="utf-8",errors="replace")
        output=result.stdout+result.stderr
        (out/(label+"_tests.txt")).write_text(output,encoding="utf-8")
        match=re.search(r"Ran (\d+) tests?",output)
        rows.append({"suite":label,"passed":result.returncode==0,"tests":int(match.group(1)) if match else 0})
    files=[p for name in ("Week 1","Week 2","Week 3","Week 4","Week 5","Week 6","project","scripts")
           for p in (ROOT/name).rglob("*.py") if "__pycache__" not in p.parts]
    files.append(ROOT/"course_embeddings.py")
    for path in files:
        ast.parse(path.read_text(encoding="utf-8-sig"),filename=str(path))
    def read(path):
        return json.loads((ROOT/path).read_text(encoding="utf-8"))
    pressure=read("Week 4/evidence/s11/pressure_check.json")
    poison=read("Week 4/evidence/s11/poison_check.json")
    memory=read("project/memory_live_check.json")
    local_knowledge=read("project/knowledge_local_check.json")
    final_live=read("project/evidence/final_live/summary.json")
    evaluation=read("project/eval_report.json")
    week4 = read("Week 4/evidence/recheck/summary.json")
    week5_reports = (
        read("Week 5/evidence/offline_checks/summary.json"),
        read("Week 5/evidence/live_checks/summary_04_06_07_08.json"),
        read("Week 5/evidence/live_checks/summary_04.json"),
    )
    week6_reports = (
        read("Week 6/evidence/offline_checks/summary.json"),
        read("Week 6/evidence/live_checks/summary_09_10_11_12.json"),
        read("Week 6/evidence/live_checks/summary_14_15_17_18.json"),
    )
    later_labs = {
        name: {row["lab"]: row["exit_code"] for report in reports for row in report["results"]}
        for name, reports in (("week5", week5_reports), ("week6", week6_reports))
    }
    integrations = {
        "crewai": read("Week 6/evidence/crewai/summary.json")["passed"],
        "localhost_n8n": read("Week 6/evidence/local_n8n/summary.json")["passed"],
        "local_langsmith_traces": read("Week 6/evidence/local_traces/summary.json")["passed"],
    }
    passed=all(row["passed"] for row in rows) and all(r["passed"] for r in (pressure,poison,memory,local_knowledge))
    passed=passed and all(r["exit_code"]==0 for r in final_live["results"]) and evaluation["original_passed"]>=4
    passed = passed and week4["passed"] and all(integrations.values())
    passed = passed and len(later_labs["week5"]) == 8 and len(later_labs["week6"]) == 10
    passed = passed and all(code == 0 for labs in later_labs.values() for code in labs.values())
    report={"recorded_at_utc":datetime.now(timezone.utc).isoformat(),"passed":passed,
            "offline_test_suites":rows,"offline_tests":sum(row["tests"] for row in rows),
            "syntax_checked_python_files":len(files),"memory_pressure_checker":pressure["passed"],
            "poison_checker":poison["passed"],"live_project_memory":memory["passed"],
            "local_knowledge_handoff":local_knowledge["passed"],"final_live_checks":final_live,
            "evaluation":{"original_passed":evaluation["original_passed"],**evaluation["summary"]},
            "week4_recheck": week4["checks"], "week5_and_week6_lab_exit_codes": later_labs,
            "week6_integrations": integrations,
            "personal_submission":"Day 10 receipt generated locally. Instructor submission, recordings, and personal review are separate."}
    (ROOT/"VALIDATION_REPORT.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
    return int(not passed)


if __name__=="__main__":
    raise SystemExit(main())
