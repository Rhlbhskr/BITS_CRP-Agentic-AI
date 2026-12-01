"""Run the same goal with explicit action summaries and a weaker prompt."""
import importlib
import json
from pathlib import Path

lab=importlib.import_module("01_react_agent")

if __name__=="__main__":
    rows=[]
    for label,prompt in (("explicit_summaries",lab.REACT_SYSTEM),("weaker_prompt","Use the provided tools when useful and answer concisely.")):
        agent=lab.ReActAgent(system=prompt)
        agent.client.client=agent.client.client.with_options(timeout=25,max_retries=0)
        agent.register(lab.get_temperature,lab.TEMP_SCHEMA)
        answer=agent.run("Which is hotter right now, Dubai or London, and by how much?")
        rows.append({"variant":label,"model":agent.client._default_model(),"answer":answer,"model_steps":agent.steps,
                     "tool_calls":sum(s["action"] is not None for s in agent.trace),"trace":agent.trace})
    path=Path(__file__).resolve().parents[1]/"evidence"/"prompt_comparison.json"
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(rows,indent=2),encoding="utf-8")
    print(json.dumps(rows,indent=2))
