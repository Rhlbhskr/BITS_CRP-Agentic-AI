"""Plan, execute and synthesize using the supplied course planner."""
from architecture_demo import GOAL, make_agent
from kit_planner import run_plan
import json

if __name__ == "__main__":
    result = run_plan(make_agent(), GOAL)
    print(json.dumps(result, indent=2))
