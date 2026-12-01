"""Week 2 failure suite: no API keys or network calls required."""
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import requests

ROOT = Path(__file__).resolve().parents[1] / "skeleton"
sys.path.insert(0, str(ROOT))


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


labs = {n: load(n) for n in ("01_first_tool_call", "02_function_schemas", "03_tool_calling_agent",
                            "04_api_tool", "05_multi_api_agent", "06_webhook_tool", "07_milestone_agent")}


def response(data):
    value = Mock(status_code=200)
    value.json.return_value = data
    return value


GEO = {"results": [{"name": "Dubai", "latitude": 25.2, "longitude": 55.3}]}


class LabsTests(unittest.TestCase):
    def test_schemas_and_currency(self):
        lab = labs["02_function_schemas"]
        self.assertEqual(len(labs["01_first_tool_call"].TOOLS), 1)
        self.assertEqual(len(lab.TOOLS), 2)
        call = SimpleNamespace(name="convert_currency", arguments={"amount": 40, "to_currency": "AED"})
        self.assertEqual(lab.run_tool(call), 146.8)
        for args in ({}, {"amount": True, "to_currency": "AED"}, {"amount": 1, "to_currency": "XXX"}, []):
            call.arguments = args
            self.assertTrue(lab.run_tool(call).startswith("error:"))

    def test_tool_loops_and_matching_ids(self):
        for name in ("03_tool_calling_agent", "05_multi_api_agent", "06_webhook_tool", "07_milestone_agent"):
            with self.subTest(lab=name):
                lab = labs[name]
                call = SimpleNamespace(name="add", arguments={"a": 25, "b": 40}, id="call_1")
                first = SimpleNamespace(wants_tools=True, tool_calls=[call], raw_message={"role": "assistant"})
                final = SimpleNamespace(wants_tools=False, text="65")
                history = []
                def chat(messages, **kwargs):
                    history.append(list(messages))
                    return first if len(history) == 1 else final
                client = SimpleNamespace(chat=chat)
                with patch.object(lab, "LLMClient", return_value=client):
                    agent = lab.ToolAgent()
                agent.register(lambda a, b: a+b, {"function": {"name": "add"}})
                self.assertEqual(agent.run("add prices"), "65")
                self.assertEqual(history[-1][-1], {"role": "tool", "tool_call_id": "call_1", "content": "65"})
                call.name = "unknown"
                self.assertTrue(agent._run_tool(call).startswith("error:"))

    def test_http_tools_reject_bad_inputs_without_network(self):
        for name in ("04_api_tool", "05_multi_api_agent", "07_milestone_agent"):
            lab = labs[name]
            tools = [lab.get_current_temperature] + ([lab.get_elevation] if hasattr(lab, "get_elevation") else [])
            with patch.object(lab.requests, "get") as get:
                for tool in tools:
                    for city in ("", " ", None, 12):
                        self.assertTrue(tool(city).startswith("error:"))
                get.assert_not_called()

    def test_http_success_and_failure_contract(self):
        for name in ("04_api_tool", "05_multi_api_agent", "07_milestone_agent"):
            lab = labs[name]
            for tool_name, payload, expected in (
                ("get_current_temperature", {"current": {"temperature_2m": 30}}, "30"),
                ("get_elevation", {"elevation": [12]}, "12"),
            ):
                if not hasattr(lab, tool_name):
                    continue
                tool = getattr(lab, tool_name)
                with self.subTest(lab=name, tool=tool_name):
                    with patch.object(lab.requests, "get", side_effect=[response(GEO), response(payload)]):
                        self.assertIn(expected, tool("Dubai"))
                    for bad in (None, [], {}, {"results": []}, {"results": [None]}, {"results": [{}]}):
                        with patch.object(lab.requests, "get", return_value=response(bad)):
                            self.assertTrue(tool("Dubai").startswith("error:"))
                    for error in (requests.Timeout(), requests.ConnectionError(), ValueError("bad JSON")):
                        with patch.object(lab.requests, "get", side_effect=error):
                            self.assertTrue(tool("Dubai").startswith("error:"))
                    for bad in (None, [], {}, {"current": None}, {"current":{"temperature_2m":None}},
                                {"current":{"temperature_2m":"hot"}}, {"elevation": []}, {"elevation":[None]}, {"elevation":"wrong"}):
                        with patch.object(lab.requests, "get", side_effect=[response(GEO), response(bad)]):
                            self.assertTrue(tool("Dubai").startswith("error:"))

    def test_webhook_mock_validation_and_outages(self):
        for name in ("06_webhook_tool", "07_milestone_agent"):
            lab = labs[name]
            with patch.object(lab, "WEBHOOK_URL", None), patch.object(lab.requests, "post") as post:
                self.assertFalse(str(lab.trigger_workflow("build_passed", {"build": 7})).startswith("error:"))
                for event, payload in (("", {}), (None, {}), ("event", []), ("event", False), ("event", "bad")):
                    self.assertTrue(lab.trigger_workflow(event, payload).startswith("error:"))
                post.assert_not_called()
            with patch.object(lab, "WEBHOOK_URL", "https://example.invalid/mock"):
                for error in (requests.Timeout(), requests.ConnectionError(), TypeError("bad payload")):
                    with patch.object(lab.requests, "post", side_effect=error):
                        self.assertTrue(lab.trigger_workflow("event", {}).startswith("error:"))

    def test_milestone_registers_all_three_tools(self):
        lab = labs["07_milestone_agent"]
        with patch.object(lab, "LLMClient", return_value=Mock()):
            agent = lab.build_agent()
        self.assertEqual(set(agent.functions), {"get_current_temperature", "get_elevation", "trigger_workflow"})


if __name__ == "__main__":
    unittest.main()
