"""Verify code-checkable facts before asking the evidence-aware critic."""
from architecture_demo import GOAL, make_agent
from kit_reflect import reflect
import json


def verify(answer, agent):
    # Demo readings are 38 and 14, so the difference is 24, not an LLM judgement.
    issues = []
    if "24" not in str(answer):
        issues.append("State the correct difference: 24 C.")
    if len(agent.evidence()) < 2:
        issues.append("Read both cities before comparing.")
    return issues


if __name__ == "__main__":
    result = reflect(make_agent(), GOAL, rubric=["Dubai is hotter", "Difference agrees with both readings"],
                     verifier=verify, budget=2)
    print(json.dumps(result, indent=2))
    if result["status"] != "confirmed":
        raise SystemExit(1)
