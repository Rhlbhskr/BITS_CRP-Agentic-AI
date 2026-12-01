"""Label the model and search calls so they can be found in a trace."""
import os, sys, json, time
from typing import TypedDict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, ".."))
from utils.llm_client import LLMClient
from utils.kb_search import KnowledgeBase
from utils.graph_kit import StateGraph, END, USING
from langsmith import traceable                          # the decorator that makes a function a step in the trace

with open(os.path.join(HERE, "data", "chunks.json"), encoding="utf-8") as source:
    chunks = json.load(source)
kb = KnowledgeBase(chunks)
client = LLMClient()

CALLS = {"model": 0, "search": 0}                         # a local count, so you can check the trace against it


# Make the two helpers show up in the trace
@traceable(name="ask_model")
def ask_model(rules, message):
    CALLS["model"] += 1
    return client.get_completion(message, system_message=rules, temperature=0)


@traceable(name="search_kb")
def search_kb(question):
    CALLS["search"] += 1
    return kb.search(question)


# Desk
RESEARCHER_RULES = """You are the Researcher of the Lumo support desk.
You get a customer question and search results. Write short notes for a colleague: one fact per line, each line
ending with the [id] of the result it came from. If no result helps, write exactly: NOTHING FOUND"""

WRITER_RULES = """You are the Writer of the Lumo support desk.
Use ONLY the Researcher's notes. After every fact, cite its id in square brackets, like [err-4210].
If the notes say NOTHING FOUND, reply exactly: I don't know. Two sentences, friendly and plain."""


# The thing the trace will show you
REWRITES = []


def research_node(state):
    question = state["question"]
    found = list(search_kb(question))
    for pattern in REWRITES:
        found += list(search_kb(pattern % question))
    seen, lines = set(), []
    for chunk_id, text in found:
        if chunk_id not in seen:
            seen.add(chunk_id)
            lines.append("[%s] %s" % (chunk_id, text))
    notes = ask_model(RESEARCHER_RULES, "Question: %s\n\nSearch results:\n%s" % (question, "\n".join(lines)))
    return {"notes": notes, "path": state["path"] + ["research"]}


def write_node(state):
    reply = ask_model(WRITER_RULES, "Customer question: %s\n\nResearcher's notes:\n%s" % (state["question"], state["notes"]))
    return {"reply": reply, "path": state["path"] + ["write"]}


class State(TypedDict, total=False):
    question: str
    notes: str
    reply: str
    path: list


graph = StateGraph(State)
graph.add_node("research", research_node)
graph.add_node("write", write_node)
graph.set_entry_point("research")
graph.add_edge("research", "write")
graph.add_edge("write", END)
workflow = graph.compile()


# Name your run so you can find it
YOUR_NAME = os.getenv("COURSE_STUDENT_LABEL", "course-lab")


def trace_config():
    return {
        "run_name": "lumo-desk",
        "tags": ["session-17"],
        "metadata": {"student": YOUR_NAME, "rewrites": len(REWRITES)},
    }


def run(question):
    return workflow.invoke({"question": question, "path": []}, config=trace_config())


# Run it
TESTS = [
    "How long is the warranty on the Falcon S2 Pro, and can I return it?",
    "The display says E-4210. What should I do?",
    "Do you sell the Pixel 9 phone?",
]

tracing = os.getenv("LANGSMITH_TRACING", "").lower() == "true"
print("Graph engine :", USING)
print("Tracing      :", "ON - this run will appear in LangSmith" if tracing else
      "OFF - set LANGSMITH_TRACING=true and LANGSMITH_API_KEY in your .env, or you will see nothing in LangSmith")
cfg = trace_config()
print("Run config   :", cfg if cfg else "{} (using LangGraph defaults)")
print()

started = time.time()
for question in TESTS:
    CALLS["model"] = CALLS["search"] = 0
    t0 = time.time()
    final = run(question)
    print("Q:", question)
    print("   reply            :", final["reply"])
    print("   model calls      :", CALLS["model"])
    print("   searches         :", CALLS["search"])
    print("   seconds          : %.1f" % (time.time() - t0))
    print()

print("RESULT CHECK 1: searches per question = %d (expected 1)" % CALLS["search"])
print("RESULT CHECK 2: model calls per question = %d  (2 is right: the Researcher and the Writer)" % CALLS["model"])
print("RESULT CHECK 3: all three questions took %.1f seconds in total." % (time.time() - started))
print()
print("Now open https://smith.langchain.com and find your run. Write down the three numbers above,")
print("and the same three as the trace reports them. They should agree.")


# App
import gradio as gr


def run_traced(question):
    if not question.strip():
        return "", "", ""
    CALLS["model"] = CALLS["search"] = 0
    t0 = time.time()
    final = run(question)
    return final["reply"], final["notes"], "model calls: %d   searches: %d   seconds: %.1f" % (
        CALLS["model"], CALLS["search"], time.time() - t0)


with gr.Blocks(title="Traced desk") as app:
    gr.Markdown("## The desk, with the lights on\nEvery question you ask here appears in LangSmith as a run called `lumo-desk`.")
    box = gr.Textbox(label="Customer question", placeholder="for example: The display says E-4210")
    reply_box = gr.Textbox(label="Reply", lines=3)
    notes_box = gr.Textbox(label="The Researcher's notes", lines=5)
    cost_box = gr.Textbox(label="What this run cost")
    box.submit(run_traced, box, [reply_box, notes_box, cost_box])
    gr.Button("Ask the desk", variant="primary").click(run_traced, box, [reply_box, notes_box, cost_box])
    gr.Examples(TESTS, inputs=box)

if __name__ == "__main__" and "--check" not in sys.argv:
    app.launch(inbrowser=True)
