"""Break a mock tool and verify one re-plan followed by an honest partial result."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent/"tests"))
from test_project import FakeClient, final, tool
from kit_planner import run_plan
from project import HERE, make_agent


class FailureClient(FakeClient):
    def get_completion(self,prompt,**kwargs):
        if "You are the PLANNER" in prompt:
            return '{"steps":[{"task":"Run the unavailable branch checks","tool":"run_linter_and_tests"}]}'
        return "Checks could not run; no PASS outcome can be proven."


if __name__=="__main__":
    client=FailureClient(tool("run_linter_and_tests",{"branch":"missing"}),final("error: branch not found"),
                         tool("run_linter_and_tests",{"branch":"unavailable"}),final("error: dependencies unavailable"))
    agent=make_agent(client=client)
    result=run_plan(agent,"Run unavailable checks and report honestly",verbose=False)
    assert result["replans"]==1 and result["status"]=="partial"
    report={"mode":"offline scripted model; actual project tools", "passed":True, "result":result,"trace":agent.trace,"report":agent.report}
    (HERE/"planner_failure_check.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("PASS: failed tools caused one re-plan and a partial result; no fabricated PASS")
