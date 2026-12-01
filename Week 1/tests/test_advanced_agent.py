"""Offline checks of Lab 7's tool execution and conversation protocol."""

import copy
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

from openai.types.chat import ChatCompletionMessage

SKELETON = Path(__file__).resolve().parents[1] / "skeleton"
sys.path.insert(0, str(SKELETON))
spec = importlib.util.spec_from_file_location("advanced_agent", SKELETON / "07_advanced_agent.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)


def answer(text):
    return ChatCompletionMessage(role="assistant", content=text)


def calls(*items):
    return ChatCompletionMessage(role="assistant", tool_calls=[
        {"id": call_id, "type": "function", "function": {"name": name, "arguments": arguments}}
        for call_id, name, arguments in items
    ])


class ScriptedClient:
    """Use real SDK message objects but never contact an API."""

    provider = "groq"

    def __init__(self, *replies):
        self.replies = iter(replies)
        self.requests = []
        self.client = self
        self.chat = SimpleNamespace(completions=self)

    def _default_model(self):
        return "offline-test-model"

    def with_options(self, **kwargs):
        self.options = kwargs
        return self

    def create(self, **kwargs):
        self.requests.append(copy.deepcopy(kwargs))
        reply = next(self.replies)
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(choices=[SimpleNamespace(message=reply)])


class ToolsTests(unittest.TestCase):
    def test_arithmetic_and_catalogue(self):
        self.assertEqual(lab.calculator("(23 * 7) + 19"), 180)
        self.assertEqual(lab.calculator(" -3 * (2 + 4) / 2 "), -9)
        self.assertEqual(lab.price_lookup(" Widget "), 25)

    def test_unsafe_or_invalid_expressions_become_errors(self):
        for expression in ("__import__('os').getcwd()", "(1).__class__", "True", "2**8",
                           "[1, 2]", "1/0", "1e999", "(", "", None, "1" * 201):
            with self.subTest(expression=expression):
                self.assertTrue(lab.calculator(expression).startswith("error:"))

    def test_invalid_arguments_and_unknown_tools(self):
        for name, arguments in (
            ("calculator", "{"), ("calculator", "null"), ("calculator", "[]"),
            ("calculator", "{}"), ("calculator", '{"expression": 123}'),
            ("calculator", '{"expression": "2+2", "extra": true}'),
            ("calculator", None), ("calculator", '{"expression": " "}'),
            ("price_lookup", '{"item": false}'), ("shell", '{"command": "anything"}'),
        ):
            with self.subTest(name=name, arguments=arguments):
                self.assertTrue(lab.run_tool(name, arguments).startswith("error:"))
        self.assertTrue(lab.price_lookup("missing").startswith("error:"))


class AgentTests(unittest.TestCase):
    def test_native_round_trip_and_confirmation(self):
        client = ScriptedClient(
            calls(("calc1", "calculator", '{"expression": "23*7+19"}')),
            answer("180"), answer("CONFIRM"),
        )
        self.assertEqual(lab.run_agent("Calculate (23*7)+19", client=client), "180")
        messages = client.requests[1]["messages"]
        self.assertEqual(messages[-1], {"role": "tool", "tool_call_id": "calc1", "content": "180"})
        self.assertEqual(messages[-2]["tool_calls"][0]["id"], "calc1")
        self.assertEqual(client.options, {"timeout": 30.0, "max_retries": 0})
        self.assertNotIn("tools", client.requests[-1])

    def test_multiple_tools_and_chained_calculation(self):
        client = ScriptedClient(
            calls(("p1", "price_lookup", '{"item": "widget"}'),
                  ("p2", "price_lookup", '{"item": "gadget"}')),
            calls(("c1", "calculator", '{"expression": "3*25+2*40"}')),
            answer("155"), answer("CONFIRM"),
        )
        self.assertEqual(lab.run_agent("Price of 3 widgets and 2 gadgets?", client=client), "155")
        observations = [m for m in client.requests[2]["messages"] if m["role"] == "tool"]
        self.assertEqual([(m["tool_call_id"], m["content"]) for m in observations],
                         [("p1", "25"), ("p2", "40"), ("c1", "155")])

    def test_bad_json_is_reported_to_model_and_can_be_corrected(self):
        client = ScriptedClient(
            calls(("bad", "calculator", "{")),
            calls(("good", "calculator", '{"expression": "2+2"}')),
            answer("4"), answer("CONFIRM"),
        )
        self.assertEqual(lab.run_agent("Calculate 2+2", client=client), "4")
        self.assertTrue(client.requests[1]["messages"][-1]["content"].startswith("error:"))

    def test_reflection_revises_with_tool_evidence(self):
        client = ScriptedClient(
            calls(("c1", "calculator", '{"expression": "23*7+19"}')),
            answer("179"), answer("REVISE: the calculator returned 180."),
            answer("180"), answer("CONFIRM"),
        )
        self.assertEqual(lab.run_agent("Calculate (23*7)+19", client=client), "180")
        self.assertIn('"content": "180"', client.requests[2]["messages"][-1]["content"])
        self.assertIn("REVISE:", client.requests[3]["messages"][-1]["content"])

    def test_invalid_or_empty_reflection_does_not_confirm(self):
        for verdict in ("", "Looks fine", "CONFIRM but maybe wrong", "REVISE:"):
            with self.subTest(verdict=verdict):
                client = ScriptedClient(answer("4"), answer(verdict))
                self.assertIn("unconfirmed", lab.run_agent("2+2?", client=client))

    def test_reflection_budget_stops_revisions(self):
        client = ScriptedClient(answer("5"), answer("REVISE: should be 4."),
                                answer("6"), answer("REVISE: still wrong."))
        self.assertIn("reflection budget", lab.run_agent("2+2?", client=client))
        self.assertEqual(len(client.requests), 4)

    def test_step_budget_stops_repeated_tools(self):
        client = ScriptedClient(calls(("c1", "calculator", '{"expression": "2+2"}')))
        self.assertIn("step limit", lab.run_agent("2+2?", client=client, max_steps=1))

    def test_provider_failure_and_empty_answer_stop_cleanly(self):
        self.assertIn("model request failed", lab.run_agent("2+2?", client=ScriptedClient(RuntimeError())))
        self.assertIn("reflection request failed", lab.run_agent("2+2?", client=ScriptedClient(answer("4"), RuntimeError())))
        self.assertIn("empty answer", lab.run_agent("2+2?", client=ScriptedClient(answer(""))))

    def test_invalid_goal_budgets_and_provider(self):
        self.assertTrue(lab.run_agent("").startswith("error:"))
        self.assertTrue(lab.run_agent("2+2?", max_steps=0).startswith("error:"))
        self.assertTrue(lab.run_agent("2+2?", max_reflections=0).startswith("error:"))
        client = ScriptedClient()
        client.provider = "google"
        self.assertTrue(lab.run_agent("2+2?", client=client).startswith("error:"))


if __name__ == "__main__":
    unittest.main()
