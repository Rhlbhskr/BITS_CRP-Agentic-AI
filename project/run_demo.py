"""Live PR-review demos and evaluation; all domain actions are local mocks."""
import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout,"reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8",errors="replace")

from kit_eval import run_eval
from kit_planner import run_plan
from kit_predict import predict_then_run
from kit_reflect import reflect
from project import HERE, make_agent, verify_review

GOAL = "Review PR 102: fetch its diff, run mock checks, and report REQUEST_CHANGES if they fail. Do not post."


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["react", "plan", "reflect", "eval", "predict"], default="react")
    parser.add_argument("--goal", default=GOAL)
    parser.add_argument("--knowledge", action="store_true")
    args = parser.parse_args()
    if args.mode == "eval":
        tasks = json.loads((HERE / "golden_tasks.json").read_text())
        pending = iter(tasks)
        def fresh():
            task = next(pending)
            agent = make_agent(approve=(lambda name, arguments: True) if task["id"] == "G2" else None)
            agent.task_id = task["id"]
            return agent
        def run_and_save(agent, goal):
            answer = agent.run(goal)
            agent.save_trace(str(HERE / ("trace_" + agent.task_id + ".json")))
            return answer
        run_eval(fresh, tasks_path=str(HERE / "golden_tasks.json"), label="live model, mock domain tools",
                 out=str(HERE / "eval_report.json"), runner=run_and_save)
        report = json.loads((HERE / "eval_report.json").read_text())
        report["original_passed"] = sum(r["passed"] for r in report["rows"][:5])
        (HERE / "eval_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        return 0 if report["original_passed"] >= 4 else 1
    agent = make_agent(knowledge=args.knowledge)
    if args.mode == "plan":
        result = run_plan(agent, args.goal)
        result["model"] = agent.client._default_model()
        (HERE / "plan_G3.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        if result["status"] != "ok":
            print(json.dumps(result,indent=2))
            return 1
    elif args.mode == "reflect":
        result = reflect(agent, args.goal, rubric=["Uses observed check results", "States REQUEST_CHANGES for failed checks",
                         "Never claims a real GitHub action"], verifier=verify_review, budget=2)
        (HERE / "reflection_report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        if result["status"] != "confirmed":
            print(json.dumps(result, indent=2))
            return 1
    elif args.mode == "predict":
        result = predict_then_run(agent, args.goal, logfile=str(HERE / "predictions.jsonl"))
    else:
        result = agent.run(args.goal)
        agent.print_trace()
        agent.save_trace(str(HERE / ("trace_knowledge.json" if args.knowledge else "trace.json")))
    print(json.dumps(result, indent=2) if isinstance(result, dict) else result)
    return int(isinstance(result, str) and result.startswith("Stopped:"))


if __name__ == "__main__":
    raise SystemExit(main())
