"""Compare a normal run with a deliberately constrained run on the same goal."""
from architecture_demo import Budget, GOAL, make_agent
import json

if __name__ == "__main__":
    rows = []
    for label, budget in (("normal", Budget()), ("one_tool_only", Budget(max_tool_calls=1))):
        agent = make_agent(budget=budget)
        answer = agent.run(GOAL)
        rows.append({"variant":label, "answer":answer, "report":agent.report})
    print(json.dumps(rows, indent=2))
