"""Verify model-selected remember/update/forget tools across fresh chat instances."""
import json
from pathlib import Path
import tempfile

from demo_memory import MemoryChat
from project import HERE


def main():
    rows=[]
    model=None
    with tempfile.TemporaryDirectory(prefix="pr-review-memory-") as directory:
        chat=MemoryChat(directory=directory)
        model=chat.agent.client._default_model()
        def run(instance,goal):
            answer=instance.chat(goal)
            rows.append({"goal":goal,"answer":answer,"trace":instance.agent.trace,"report":instance.agent.report})
            print(answer,flush=True)
            if instance.agent.report.get("stop_reason") != "goal_reached":
                raise RuntimeError("Live memory check stopped: " + str(instance.agent.report.get("stop_reason")))
            return answer
        run(chat,"Remember my review_format preference is bullets. Use remember_fact with slot review_format.")
        assert chat.store.recall("review_format")["value"].lower()=="bullets"
        restarted=MemoryChat(directory=directory)
        assert "bullets" in run(restarted,"Use recall_fact to tell me my saved review_format.").lower()
        run(restarted,"Change my review_format to table. Save the new preference.")
        assert restarted.store.recall("review_format")["value"].lower()=="table"
        run(restarted,"Forget my review_format. Use forget_fact.")
        assert restarted.store.recall("review_format") is None
        assert restarted.conversation.as_text()==""
        run(restarted,"Use recall_fact to check whether you still know my review_format; do not guess a value.")
        assert any(s.get("action")=="recall_fact" and str(s.get("observation","")).startswith("error:") for s in restarted.agent.trace)
        another=MemoryChat(directory=directory)
        run(another,"Use recall_fact to check whether you know my review_format after this restart; do not guess.")
        assert another.store.recall("review_format") is None
    (HERE/"memory_live_check.json").write_text(json.dumps({"passed":True,"model":model,"mode":"real model, temporary local preference store","rows":rows},indent=2),encoding="utf-8")
    print("PASS: saved, recalled after restart, updated, and forgotten in both context and persistent storage")


if __name__=="__main__":
    main()
