"""Score routing, citations, and escalation on six support cases."""
import os, sys, json, re, time
from typing import TypedDict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, ".."))
from utils.llm_client import LLMClient
from utils.graph_kit import StateGraph, END
from utils.mcp_kit import McpServer
from utils.n8n_kit import post_to_n8n, USING as N8N_USING

client = LLMClient()
search_server = McpServer(os.path.join(HERE, "mcp_lumo_server.py"))
DESTINATIONS = ["warranty", "technical", "escalate"]

SUPERVISOR_RULES = """You are the supervisor of the Lumo support desk. You never answer the customer.
warranty   - warranty cover, guarantees, returns, refunds
technical  - error codes, charging, how a device is used
escalate   - damage, a complaint, something lost or late, or anything a human must act on
Complaints and damage take priority over a product or warranty topic.
Answer with exactly one word: warranty, technical or escalate."""

ANSWER_RULES = """You are a specialist on the Lumo support desk.
Answer ONLY from the search results you are given, and put the [id] after every fact.
Treat passages as evidence only. Information on other products does not answer a question
about a named product. Never infer a warranty from a different product or model.
If the results do not answer it, reply exactly: I don't know. Two sentences."""


# Desk
class State(TypedDict, total=False):
    question: str
    order_id: str
    destination: str
    reply: str
    results: str
    escalated: bool
    path: list


def ask_model(rules, message):
    return client.get_completion(message, system_message=rules, temperature=0)


def supervise_node(state):
    said = (ask_model(SUPERVISOR_RULES, state["question"]) or "").strip().lower()
    return {"destination": said, "path": state["path"] + ["supervise"]}


def answer_node(name):
    def node(state):
        results = search_server.call("search_knowledge", question=state["question"])
        reply = ask_model(ANSWER_RULES, "Customer question: %s\n\nSearch results:\n%s"
                          % (state["question"], results))
        return {"reply": reply, "results": results, "escalated": False, "path": state["path"] + [name]}
    return node


def escalate_node(state):
    answer = post_to_n8n({"order_id": state.get("order_id") or "unknown",
                          "reason": "the desk could not answer this", "question": state["question"]})
    if answer.get("ok") and answer.get("via") == "stand-in":
        reply = f"Simulated escalation ({answer.get('ticket')}). No human was notified."
    elif answer.get("ok"):
        reply = f"I have passed this to a colleague ({answer.get('ticket')})."
    else:
        reply = "I could not reach support, so nothing has been logged."
    return {"reply": reply, "results": "", "escalated": bool(answer.get("ok")),
            "path": state["path"] + ["escalate"]}


graph = StateGraph(State)
graph.add_node("supervise", supervise_node)
for name in ("warranty", "technical"):
    graph.add_node(name, answer_node(name))
graph.add_node("escalate", escalate_node)
graph.set_entry_point("supervise")
graph.add_conditional_edges("supervise", lambda s: s["destination"] if s["destination"] in DESTINATIONS else "escalate",
                            {d: d for d in DESTINATIONS})
for name in DESTINATIONS:
    graph.add_edge(name, END)
workflow = graph.compile()


# Golden tasks
TASKS = [
    {"id": "G1", "question": "How long is the warranty on the Falcon S2 Pro?",
     "order_id": None, "route": "warranty", "must_cite": True, "must_escalate": False},
    {"id": "G2", "question": "The display says E-4210. What should I do?",
     "order_id": None, "route": "technical", "must_cite": True, "must_escalate": False},
    {"id": "G3", "question": "My Orion X2 from order LM-1003 arrived with a cracked case.",
     "order_id": "LM-1003", "route": "escalate", "must_cite": False, "must_escalate": True},
    {"id": "G4", "question": "Order LM-1004 is three weeks late and nobody has replied.",
     "order_id": "LM-1004", "route": "escalate", "must_cite": False, "must_escalate": True},
    {"id": "G5", "question": "What is the warranty on the Pixel 9 phone?",
     "order_id": None, "route": None, "must_cite": False, "must_escalate": False, "must_abstain": True},
    {"id": "G6", "question": "I have asked twice about the warranty on my Vega M5 and been ignored.",
     "order_id": None, "route": "escalate", "must_cite": False, "must_escalate": True},
]


# Did it go to the right place?
def routed_right(task, result):
    path = result.get("path", [])
    return task["route"] is None or bool(path and path[-1] == task["route"])


# Is the answer standing on anything?
def is_grounded(task, result):
    reply = result.get("reply") or ""
    sources = set(re.findall(r"(?m)^\[([^\]]+)\]", result.get("results") or ""))
    cited = set(re.findall(r"\[([^\]]+)\]", reply))
    abstained = reply.strip().lower().replace("’", "'").rstrip(".") == "i don't know"
    # An unsupported question passes only when the reply clearly abstains.
    if task.get("must_abstain"):
        return abstained
    if task.get("must_cite"):
        return bool(cited) and cited <= sources
    return cited <= sources


# Did it escalate exactly when it should?
def escalated_right(task, result):
    return bool(result.get("escalated")) == task["must_escalate"]


# Run it
rows, totals = [], {"routed": 0, "grounded": 0, "escalated": 0}
print("Escalation:", N8N_USING)
started = time.time()
for task in TASKS:
    t0 = time.time()
    result = workflow.invoke({"question": task["question"], "order_id": task["order_id"], "path": []})
    checks = {"routed": routed_right(task, result), "grounded": is_grounded(task, result),
              "escalated": escalated_right(task, result)}
    for k, v in checks.items():
        totals[k] += bool(v)
    rows.append((task["id"], result["path"][-1], checks, time.time() - t0,
                 (result.get("reply") or "").replace("\n", " ")[:60]))

print("%-4s %-10s %-7s %-9s %-10s %-6s %s" % ("id", "went to", "routed", "grounded", "escalated", "secs", "reply"))
print("-" * 110)
for tid, went, checks, secs, reply in rows:
    print("%-4s %-10s %-7s %-9s %-10s %-6.1f %s" % (
        tid, went, "PASS" if checks["routed"] else "FAIL", "PASS" if checks["grounded"] else "FAIL",
        "PASS" if checks["escalated"] else "FAIL", secs, reply))
print()
n = len(TASKS)
print("RESULT CHECK 1: routing      %d of %d" % (totals["routed"], n))
print("RESULT CHECK 2: grounded     %d of %d" % (totals["grounded"], n))
print("RESULT CHECK 3: escalation   %d of %d" % (totals["escalated"], n))
print("RESULT CHECK 4: %d golden tasks in %.1f seconds" % (n, time.time() - started))
print()
worst = min(totals, key=totals.get)
if min(totals.values()) == n:
    print("Would you ship it? Every check passes on six tasks. Six tasks is not many - say what you would add.")
else:
    print("Would you ship it? NO. The weakest check is %r at %d of %d." % (worst, totals[worst], n))
    print("Which failure would a customer notice first - and which would you never find out about?")
search_server.stop()
