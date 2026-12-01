"""Finish verification on an available model without editing the user's .env."""
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import argparse

if hasattr(sys.stdout,"reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8",errors="replace")

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--allow-policy-export",action="store_true",
                        help="Only use after explicit approval to send generated policy passages to Groq")
    args=parser.parse_args()
    model="openai/gpt-oss-20b"
    env=dict(os.environ,LLM_MODEL=model,PYTHONIOENCODING="utf-8")
    out=ROOT/"project"/"evidence"/"final_live"
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    checks=[
        ("controlled_planner",["project/run_demo.py","--mode","plan"]),
        ("prompt_comparison",["Week 3/skeleton/compare_react_prompts.py"]),
    ]
    if args.allow_policy_export:
        checks.append(("knowledge_agent",["project/run_demo.py","--knowledge","--goal","Look up the policy: does posting a review require human approval? Summarize the retrieved evidence. Do not post anything."]))
    for label,command_args in checks:
        print("Running",label,"on Groq /",model,flush=True)
        result=subprocess.run([sys.executable,*command_args],cwd=ROOT,env=env,capture_output=True,
                              text=True,encoding="utf-8",errors="replace",timeout=180)
        output=result.stdout+result.stderr
        (out/(label+".txt")).write_text(output,encoding="utf-8")
        rows.append({"check":label,"exit_code":result.returncode})
        print(output[-2500:],flush=True)
        if result.returncode:
            break
    path=ROOT/"project"/"trace_knowledge.json"
    if path.exists() and any(row["check"]=="knowledge_agent" and row["exit_code"]==0 for row in rows):
        trace=json.loads(path.read_text())["trace"]
        assert any(step.get("action")=="search_knowledge" for step in trace)
        assert not any(step.get("action")=="post_pr_review_comment" for step in trace)
    (out/"summary.json").write_text(json.dumps({"model":"groq/"+model,
        "reason":"Configured Qwen model reached its daily token allowance; .env preserved.",
        "recorded_at_utc":datetime.now(timezone.utc).isoformat(),"results":rows},indent=2),encoding="utf-8")
    return int(len(rows)!=len(checks) or any(row["exit_code"] for row in rows))


if __name__=="__main__":
    raise SystemExit(main())
