"""Route calls to the MCP server that published the tool."""
import os, sys, json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, ".."))
from utils.llm_client import LLMClient
from utils.mcp_kit import McpServer
from langsmith import get_current_run_tree, traceable

client = LLMClient()

# Two separate processes. Neither of them is in this file.
SERVERS = [McpServer(os.path.join(HERE, "mcp_lumo_server.py")),
           McpServer(os.path.join(HERE, "mcp_tickets_server.py"))]
for s in SERVERS:
    print(s.describe())
    print()


# Which server owns which tool?
def build_owners():
    owners = {}
    for server in SERVERS:
        for tool in server.tools:
            name = tool["name"]
            if name in owners:
                raise ValueError(f"Multiple MCP servers publish the tool {name!r}.")
            owners[name] = server
    return owners


OWNER = build_owners()


def tool_schemas():
    """Convert the discovered tools to the chat API's schema."""
    return [{"type": "function",
             "function": {"name": t["name"], "description": t["description"], "parameters": t["schema"]}}
            for server in SERVERS for t in server.tools]


# Make the boundary visible
# Record the server name here, on the client side of the MCP call.
@traceable(name="mcp call", metadata={"boundary": "mcp"})
def run_tool(name, arguments):
    server = OWNER.get(name)
    if server is None:
        return "NO_SUCH_TOOL: no connected server offers %r" % name
    run = get_current_run_tree()
    if run is not None:
        run.metadata.update({"server": server.name, "tool": name})
    return server.call(name, **arguments)


RULES = """You are the Lumo support desk.
Use search_knowledge for questions about products, warranties, delivery times and error codes.
Use check_order_status when the customer asks where a specific order is and gives an order id.
Use list_tickets before opening a new one, and open_ticket when the customer reports a problem that
looking something up cannot fix - damage, a complaint, or a change they want made.
Use tool results as evidence, and put the [id] after every fact that has one.
Ticket actions use a simulated store. Describe any resulting ticket as a demo ticket.
Two sentences, friendly and plain."""

MAX_STEPS = 5


@traceable(name="lumo-desk-mcp")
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
    ("The display says E-4210. What should I do?",                      "lumo-knowledge"),
    ("Where is my order LM-1002?",                                      "lumo-knowledge"),
    ("My Orion X2 from order LM-1003 arrived with a cracked case.",     "lumo-tickets"),
    ("What has already been raised about order LM-1004?",               "lumo-tickets"),
]

tracing = os.getenv("LANGSMITH_TRACING", "").lower() == "true"
print("Tracing:", "ON" if tracing else "OFF - set LANGSMITH_TRACING=true to see the boundary in LangSmith")
print("Tools discovered: %d from %d servers" % (len(tool_schemas()), len(SERVERS)))
print()

right = 0
for question, expected_server in TESTS:
    answer, used = ask(question)
    servers_hit = {OWNER[u].name for u in used if u in OWNER}
    ok = expected_server in servers_hit
    right += ok
    print("Q:", question)
    print("   tools   :", used or "none")
    print("   servers :", sorted(servers_hit) or "none", "  expected %s  %s" % (expected_server, "OK" if ok else "WRONG"))
    print("   answer  :", (answer or "").replace("\n", " ")[:140])
    print()

print("RESULT CHECK 1: the right SERVER was used in %d of %d questions." % (right, len(TESTS)))
print("RESULT CHECK 2: %d tools from %d servers, and this file contains none of them."
      % (len(tool_schemas()), len(SERVERS)))
if not OWNER:
    print("   The connected servers did not publish any tools.")
print()
print("Now open LangSmith. Under each run you should see 'mcp call' steps - and their metadata should")
print("say WHICH server each one went to. That line of metadata is the only thing standing between you")
print("and a black box.")

for s in SERVERS:
    s.stop()
