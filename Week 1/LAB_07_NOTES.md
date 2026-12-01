# Week 1, Lab 7 — native function calling

## Completed tasks

- Calculator function schema with a required string argument.
- Native SDK loop: request tools, save the assistant message, execute each call,
  and return its observation using the matching `tool_call_id`.
- Level 1: `price_lookup` as a second tool, using the catalogue from Lab 6.
- Level 2: an evidence-aware critic returns `CONFIRM` or `REVISE`; revisions go
  back into conversation history. At most two reviews and eight agent steps.
- Level 3: AST arithmetic, bounded expressions, JSON/object/argument validation,
  unknown-tool handling, clean error observations, and bounded API requests.
- Level 4: the ten-line MCP explanation below.

The critic is another model call, so its approval is not a mathematical guarantee.
The calculator itself executes arithmetic deterministically. Empty or malformed
critic replies stop with an unconfirmed result.

## Run from the repository root

```powershell
python "Week 1/skeleton/07_advanced_agent.py"
# Expected confirmed answer: 180

python "Week 1/skeleton/07_advanced_agent.py" --goal "What is the total price of 3 widgets and 2 gadgets? Look up their prices and use the calculator."
# Expected confirmed answer: 155

python -m unittest discover -s "Week 1/tests" -p "test_advanced_agent.py" -v
```

Live runs use the existing `.env` and require `LLM_PROVIDER=groq` or `openai`
with that provider's key. Offline tests script model responses; they check the
tool protocol, chained calls, malformed input, reflection and stopping behaviour.

Verified on 31 October 2026: all 12 offline tests passed. Live Groq runs returned
180 for the arithmetic goal and 155 after two catalogue lookups and a calculation;
both answers received `CONFIRM` from the critic.

## Level 4 — how MCP would change this agent (10 lines)

1. Today this script defines tool schemas and dispatches Python functions itself.
2. An MCP server could expose the calculator and price catalogue as shared tools.
3. The agent application would connect to that server through an MCP client.
4. The client would discover tool names, descriptions and input schemas from the server.
5. An adapter could translate those discovered definitions into the model provider's tool format.
6. The model would still select a tool and supply arguments for the application to process.
7. Instead of local `DISPATCH`, the client would invoke the selected server tool.
8. Its result would return to the agent as an observation for the next model call.
9. Other MCP-compatible applications could reuse the same server without duplicating its tools.
10. Input validation, access controls, approval for risky actions and loop budgets would still matter.

References: [OpenAI function calling](https://developers.openai.com/api/docs/guides/function-calling)
and [OpenAI MCP server guidance](https://developers.openai.com/api/docs/mcp).
