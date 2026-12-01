"""Try the PR reviewer with sample pull requests and local mock actions."""
import argparse
import json
import sys

from kit_eval import run_eval
from kit_planner import run_plan
from kit_predict import predict_then_run
from kit_reflect import reflect
from project import HERE, make_agent, verify_review

GOAL = "Review PR 102: fetch its diff, run mock checks, and report REQUEST_CHANGES if they fail. Do not post."


def evaluate_project():
    tasks_path = HERE / "golden_tasks.json"
    report_path = HERE / "eval_report.json"
    tasks = iter(json.loads(tasks_path.read_text(encoding="utf-8")))

    def make_task_agent():
        task = next(tasks)
        # G2 is the only task that approves posting to the local mock.
        approve = (lambda name, arguments: True) if task["id"] == "G2" else None
        agent = make_agent(approve=approve)
        agent.task_id = task["id"]
        return agent

    def run_task(agent, goal):
        answer = agent.run(goal)
        agent.save_trace(str(HERE / f"trace_{agent.task_id}.json"))
        return answer

    run_eval(
        make_task_agent,
        tasks_path=str(tasks_path),
        label="live model, mock domain tools",
        out=str(report_path),
        runner=run_task,
    )
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["original_passed"] = sum(row["passed"] for row in report["rows"][:5])
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return int(report["original_passed"] < 4)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["react", "plan", "reflect", "eval", "predict"], default="react")
    parser.add_argument("--goal", default=GOAL)
    parser.add_argument("--knowledge", action="store_true")
    args = parser.parse_args()

    if args.mode == "eval":
        return evaluate_project()

    agent = make_agent(knowledge=args.knowledge)
    failed = False
    if args.mode == "plan":
        result = run_plan(agent, args.goal)
        result["model"] = agent.client._default_model()
        (HERE / "plan_G3.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        failed = result["status"] != "ok"
    elif args.mode == "reflect":
        rubric = [
            "Uses observed check results",
            "States REQUEST_CHANGES for failed checks",
            "Never claims a real GitHub action",
        ]
        result = reflect(agent, args.goal, rubric=rubric, verifier=verify_review, budget=2)
        (HERE / "reflection_report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        failed = result["status"] != "confirmed"
    elif args.mode == "predict":
        result = predict_then_run(agent, args.goal, logfile=str(HERE / "predictions.jsonl"))
    else:
        result = agent.run(args.goal)
        agent.print_trace()
        trace_file = "trace_knowledge.json" if args.knowledge else "trace.json"
        agent.save_trace(str(HERE / trace_file))

    if isinstance(result, dict):
        print(json.dumps(result, indent=2))
    else:
        print(result)
    stopped = isinstance(result, str) and result.startswith("Stopped:")
    return int(failed or stopped)


if __name__ == "__main__":
    raise SystemExit(main())
