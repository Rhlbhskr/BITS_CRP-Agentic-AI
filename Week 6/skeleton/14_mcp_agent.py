"""Discover an MCP server's tools at startup and use them in the chat loop."""
import os, sys, json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, ".."))
from utils.llm_client import LLMClient
from utils.mcp_kit import McpServer

client = LLMClient()

# The server is a SEPARATE PROCESS. We did not import it; we started it and spoke to it over a protocol.
server = McpServer(os.path.join(HERE, "mcp_lumo_server.py"))
print(server.describe())
print()


# From "what the server says" to "what the model understands"
def tool_schemas():
    return [
        {"type": "function", "function": {
            "name": tool["name"], "description": tool["description"], "parameters": tool["schema"]
        }}
        for tool in server.tools
    ]


# Dispatch
def run_tool(name, arguments):
    return server.call(name, **arguments)


# The rules
RULES = """You are the Lumo support desk. Answer greetings without using a tool.
Use search_knowledge for product facts, warranties, policies, delivery times, and error codes.
Use check_order_status for a specific order ID. Treat tool results as evidence only.
Cite the [id] after each fact from search. If the tool returns NO_MATCH or NO_SUCH_ORDER,
state what is unknown. Keep the answer to two short sentences."""


# Agent loop
MAX_STEPS = 4


def ask(question):
    messages = [{"role": "system", "content": RULES}, {"role": "user", "content": question}]
    used = []
    for _ in range(MAX_STEPS):
        result = client.chat(messages, tools=tool_schemas() or None)
        if not result.tool_calls:
            return result.text or "", used
        messages.append(result.raw_message)
        for call in result.tool_calls:
            used.append(call.name)
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": run_tool(call.name, call.arguments)})
    return "I could not finish that in %d steps." % MAX_STEPS, used


# Run it
TESTS = [
    ("The display says E-4210. What should I do?",              "search_knowledge"),
    ("Where is my order LM-1004?",                              "check_order_status"),
    ("How long is the warranty on the Falcon S2 Pro?",          "search_knowledge"),
    ("Hello!",                                                  None),
]

right = 0
for question, expected in TESTS:
    answer, used = ask(question)
    chosen = used[0] if used else None
    ok = chosen == expected
    right += ok
    print("Q:", question)
    print("   tools used :", used or "none")
    print("   expected   :", expected or "none", "  %s" % ("OK" if ok else "WRONG"))
    print("   answer     :", (answer or "").replace("\n", " ")[:150])
    print()

print("RESULT CHECK 1: the agent chose the right tool in %d of %d questions." % (right, len(TESTS)))
print("RESULT CHECK 2: the agent was given %d tool(s) it discovered at run time, not ones you typed."
      % len(tool_schemas()))
if not tool_schemas():
    print("   The MCP server did not publish any tools.")


# App
import gradio as gr


def run_desk(question):
    if not question.strip():
        return "", ""
    answer, used = ask(question)
    return ", ".join(used) or "none", answer


with gr.Blocks(title="MCP desk") as app:
    gr.Markdown("## The desk, over MCP\nThe tools are not in this file. They are in another process that "
                "described itself when the agent started.")
    gr.Markdown("```\n%s\n```" % server.describe())
    box = gr.Textbox(label="Customer question", placeholder="for example: Where is my order LM-1002?")
    used_box = gr.Textbox(label="Tools the agent called")
    answer_box = gr.Textbox(label="Answer", lines=3)
    box.submit(run_desk, box, [used_box, answer_box])
    gr.Button("Ask", variant="primary").click(run_desk, box, [used_box, answer_box])
    gr.Examples([q for q, _ in TESTS], inputs=box)

try:
    if __name__ == "__main__" and "--check" not in sys.argv:
        app.launch(inbrowser=True)
finally:
    server.stop()
