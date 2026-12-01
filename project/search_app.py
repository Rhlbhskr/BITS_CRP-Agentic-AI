"""Gradio search over the project's policy documents; no external LLM calls."""
from functools import lru_cache
from retrieval import KnowledgeIndex
import gradio as gr


@lru_cache(maxsize=1)
def index():
    return KnowledgeIndex()


def find(question, department):
    return [[row["score"],row["source"],row["section"],row["text"]]
            for row in index().search(question,department or None)]


demo=gr.Interface(fn=find,inputs=[gr.Textbox(label="Question"),gr.Dropdown(choices=["","safety","memory","operations"],value="",label="Department")],
                  outputs=gr.Dataframe(headers=["score","source","section","evidence"]),
                  title="PR reviewer policy search",analytics_enabled=False)

if __name__ == "__main__":
    import sys
    if "--check" in sys.argv:
        results=find("Does posting require human approval?","safety")
        assert results and all(row[1]=="REVIEW_POLICY.md" for row in results)
        assert isinstance(demo,gr.Interface)
        print("PASS: real semantic search, metadata filter, and Gradio interface")
    else:
        demo.launch()
