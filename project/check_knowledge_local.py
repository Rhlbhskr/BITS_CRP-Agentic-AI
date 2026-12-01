"""Verify the retrieval-agent hand-off locally; never call an external model."""
import json
from types import SimpleNamespace
from project import HERE, make_agent


class LocalProtocolClient:
    """Script the tool request, then render the actual retrieved passage."""
    def chat(self,messages,**kwargs):
        results=[message for message in messages if isinstance(message,dict) and message.get("role")=="tool"]
        if not results:
            arguments={"query":"Does posting a review require human approval?"}
            call=SimpleNamespace(id="local_search_1",name="search_knowledge",arguments=arguments)
            raw={"role":"assistant","content":"Search the actual local policies.","tool_calls":[{
                "id":call.id,"type":"function","function":{"name":call.name,"arguments":json.dumps(arguments)}}]}
            return SimpleNamespace(text=raw["content"],wants_tools=True,tool_calls=[call],raw_message=raw)
        evidence=json.loads(results[-1]["content"])
        return SimpleNamespace(text="Local evidence renderer: "+evidence[0]["text"],wants_tools=False)


if __name__=="__main__":
    agent=make_agent(client=LocalProtocolClient(),knowledge=True)
    answer=agent.run("Look up whether posting a review requires human approval.")
    search=next(s for s in agent.trace if s["action"]=="search_knowledge")
    rows=json.loads(search["observation"])
    assert any(row["source"]=="REVIEW_POLICY.md" and row["section"]=="Human approval" for row in rows)
    assert not any(s["action"]=="post_pr_review_comment" for s in agent.trace)
    assert "approval" in answer.lower()
    report={"passed":True,"mode":"local scripted protocol with REAL cached multilingual embeddings; no external LLM",
            "answer":answer,"trace":agent.trace,"report":agent.report}
    (HERE/"knowledge_local_check.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("PASS: native tool protocol -> actual local semantic search -> grounded passage; no policy export")
