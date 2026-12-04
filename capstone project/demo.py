"""Run the missing-batch demonstration with live or scripted model responses."""
import argparse
import contextlib
import json
import os
import sys

from agent.workflow import execute_and_verify
from fixtures import ScriptedModel, SHARJAH
from pipeline import Pipeline
from runbooks import Runbooks
from runtime import live_model, run_investigation, save_trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=os.getenv("PIPELINE_DATA_DIR", ".runtime"))
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--approve", action="store_true", help="Record explicit approval for this synthetic demo")
    parser.add_argument("--transport", choices=("local", "http", "mcp"), default="local")
    parser.add_argument("--retrieval", choices=("lexical", "semantic"))
    args = parser.parse_args()
    pipeline = Pipeline(args.root)
    pipeline.initialize(reset=args.reset)
    runbooks = Runbooks(pipeline.root, args.retrieval or ("semantic" if args.live else "lexical"))
    model = live_model() if args.live else ScriptedModel()
    before = pipeline.get_pipeline_status("all")["actual"]
    blocked = pipeline.replay_batch(SHARJAH)
    with contextlib.redirect_stdout(sys.stderr):
        result = run_investigation(
            pipeline, runbooks, model, "Investigate missing Sharjah orders after the failed batch.", transport=args.transport
        )
    proposal = result["proposal"]
    report = dict(mode="live model" if args.live else "scripted model fixture with real tools",
                  before=before, unauthorized_replay=blocked, investigation=result)
    if proposal and args.approve:
        decision = pipeline.decide(proposal["id"], "demo-operator", "approve")
        report["approval"] = decision
        report["execution"] = execute_and_verify(pipeline, proposal["id"], "demo-operator")
        report["retry"] = execute_and_verify(pipeline, proposal["id"], "demo-operator")["recovery"]
        save_trace(pipeline, result["run_id"] + "-recovery", report["execution"])
    report["after"] = Pipeline(args.root).get_pipeline_status("all")["actual"]
    print(json.dumps(report, indent=2, ensure_ascii=True))
    success = proposal and (not args.approve or (report["after"] == 3000 and report["execution"]["status"] == "verified"))
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
