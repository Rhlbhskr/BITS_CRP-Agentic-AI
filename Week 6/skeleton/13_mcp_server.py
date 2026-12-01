"""Expose Lumo search and order status as two MCP tools."""
import os, sys, json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, ".."))
from mcp.server.fastmcp import FastMCP
from utils.kb_search import KnowledgeBase

mcp = FastMCP("lumo-knowledge")

with open(os.path.join(HERE, "data", "chunks.json"), encoding="utf-8") as source:
    chunks = json.load(source)
kb = KnowledgeBase(chunks) if "--check" not in sys.argv else None

ORDERS = {                                               # a stand-in for the orders system
    "LM-1001": ("shipped", "arrives Tuesday, courier reference DXB-44821"),
    "LM-1002": ("packing", "leaves our Dubai warehouse tomorrow"),
    "LM-1003": ("delivered", "signed for on 12 November"),
    "LM-1004": ("held", "the address could not be verified - we have emailed the customer"),
}


# Publish the search
# FastMCP uses the function signature and docstring to describe the tool.
@mcp.tool()
def search_knowledge(question: str, top_k: int = 3) -> str:
    """Find Lumo product, delivery, warranty, and error-code passages with source IDs."""
    found = kb.search(question, k=top_k)
    if not found:
        return "NO_MATCH"
    return "\n".join("[%s] %s" % (chunk_id, text) for chunk_id, text in found)


# Your type hints ARE the API
@mcp.tool()
def check_order_status(order_id: str) -> str:
    """Look up a Lumo order's delivery status by its order ID, such as LM-1001."""
    found = ORDERS.get(order_id.strip().upper())
    if not found:
        return "NO_SUCH_ORDER: there is no order %s" % order_id
    status, detail = found
    return "Order %s is %s: %s" % (order_id.strip().upper(), status, detail)


# Run it
if "--check" in sys.argv:
    # Start a copy of this very file as a server and ask it what it offers - exactly what any other
    # program would see. (utils/mcp_kit.py hides the asyncio; read it when you are curious.)
    from utils.mcp_kit import McpServer

    try:
        server = McpServer(os.path.abspath(__file__))
    except RuntimeError as e:
        print("The server did not start:\n   %s" % e)
        print("\nIf you have not changed anything yet, check that  pip install mcp  worked,")
        print("and that your local embedding model or OpenAI embedding key is available.")
        sys.exit(1)
    print(server.describe())
    print()
    tools = {t["name"]: t for t in server.tools}
    checks = [
        ("search_knowledge is published", "search_knowledge" in tools),
        ("check_order_status is published", "check_order_status" in tools),
        ("search_knowledge has a real description",
         len(tools.get("search_knowledge", {}).get("description", "")) > 40),
        ("check_order_status has a real description",
         len(tools.get("check_order_status", {}).get("description", "")) > 40),
        ("top_k is optional, question is required",
         tools.get("search_knowledge", {}).get("schema", {}).get("required", []) == ["question"]),
    ]
    for label, ok in checks:
        print("%s  %s" % ("PASS" if ok else "FAIL", label))
    print()
    print("RESULT CHECK: %d of %d." % (sum(ok for _, ok in checks), len(checks)))
    if all(ok for _, ok in checks):
        print("Try it:", server.call("search_knowledge", question="The display says E-4210")[:120])
        print("Try it:", server.call("check_order_status", order_id="LM-1004"))
    server.stop()
    sys.exit(0 if all(ok for _, ok in checks) else 1)

# Line that makes this a server
mcp.run(transport="stdio")
