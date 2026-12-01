import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit_agent import Budget
from kit_reflect import critique, reflect
from kit_planner import run_plan
from project import ReviewWorkspace, make_agent, verify_review


def tool(name, arguments, id="c1"):
    call = SimpleNamespace(name=name, arguments=arguments, id=id)
    return SimpleNamespace(text="Use the required evidence.", wants_tools=True, tool_calls=[call],
                           raw_message={"role": "assistant", "content": None,
                                        "tool_calls": [{"id": id, "type": "function", "function": {
                                            "name": name, "arguments": json.dumps(arguments)}}]})


class FakeClient:
    def __init__(self, *replies, critic='{"verdict":"CONFIRM","issues":[]}'):
        self.replies, self.critic = iter(replies), critic

    def chat(self, *args, **kwargs):
        return next(self.replies)

    def get_completion(self, *args, **kwargs):
        return self.critic


def final(text):
    return SimpleNamespace(text=text, wants_tools=False)


class ProjectTests(unittest.TestCase):
    def test_planner_enforces_the_shared_tool_budget(self):
        client=FakeClient(tool("fetch_pr_diff",{"pr_number":101}),critic='{"steps":[{"task":"Fetch PR 101","tool":"fetch_pr_diff"}]}')
        agent=make_agent(client=client,budget=Budget(max_tool_calls=0))
        result=run_plan(agent,"Fetch 101",verbose=False)
        self.assertEqual(result["status"],"tool_budget")
        self.assertEqual(agent.report["tool_calls"],0)

    def test_planner_keeps_trace_and_rejects_unknown_plan_tools(self):
        client=FakeClient(tool("fetch_pr_diff",{"pr_number":101}),final("101 add"),
                          critic='{"steps":[{"task":"Fetch PR 101","tool":"fetch_pr_diff"}]}')
        agent=make_agent(client=client)
        result=run_plan(agent,"Fetch 101",verbose=False)
        self.assertEqual(result["status"],"ok")
        self.assertEqual(agent.trace[0]["action"],"fetch_pr_diff")
        client=FakeClient(critic='{"steps":[{"task":"Run shell","tool":"shell"}]}')
        self.assertEqual(run_plan(make_agent(client=client),"goal",verbose=False)["status"],"invalid_plan")

    def test_tools_validate_inputs(self):
        workspace = ReviewWorkspace()
        for value in (None, "101", -1, True):
            self.assertTrue(workspace.fetch_pr_diff(value).startswith("error:"))
        self.assertTrue(workspace.fetch_pr_diff(999).startswith("error:"))
        self.assertTrue(workspace.run_linter_and_tests(None).startswith("error:"))
        self.assertTrue(workspace.run_linter_and_tests("unavailable").startswith("error:"))
        self.assertTrue(workspace.post_pr_review_comment(101, "").startswith("error:"))

    def test_chain_and_trace(self):
        agent = make_agent(client=FakeClient(tool("fetch_pr_diff", {"pr_number":101}),
                                            tool("run_linter_and_tests", {"branch":"feature/add"}), final("101 PASS")))
        self.assertEqual(agent.run("Review 101"), "101 PASS")
        self.assertEqual(agent.report["tool_calls"], 2)
        self.assertEqual(len(agent.evidence()), 2)

    def test_approval_denial_prevents_side_effect(self):
        agent = make_agent(client=FakeClient(tool("post_pr_review_comment", {"pr_number":101,"comment_body":"reviewed"}), final("Needs approval")))
        agent.run("Post review")
        self.assertEqual(agent.workspace.reviews, [])
        self.assertIn("not approve", agent.trace[0]["observation"])

    def test_approved_mock_and_unknown_tool(self):
        agent = make_agent(client=FakeClient(), approve=lambda *args: True)
        call = SimpleNamespace(name="post_pr_review_comment", arguments={"pr_number":101,"comment_body":"PASS"})
        self.assertIn("mock review posted", agent._run_tool(call))
        self.assertEqual(len(agent.workspace.reviews), 1)
        call.name = "shell"
        self.assertTrue(agent._run_tool(call).startswith("error:"))

    def test_repeat_and_tool_guards(self):
        repeated = lambda: tool("fetch_pr_diff", {"pr_number":101})
        agent = make_agent(client=FakeClient(repeated(), repeated(), repeated()))
        agent.run("Repeat")
        self.assertEqual(agent.report["stop_reason"], "repeat_guard")
        agent = make_agent(client=FakeClient(repeated()), budget=Budget(max_tool_calls=0))
        agent.run("No calls")
        self.assertEqual(agent.report["stop_reason"], "tool_budget")

    def test_critic_fails_closed(self):
        for critic in ("", "{}", "[]", '{"verdict":"CONFIRM"}', '{"verdict":"CONFIRM","issues":["wrong"]}'):
            agent = make_agent(client=FakeClient(critic=critic))
            self.assertEqual(critique(agent,"goal","unproven",["evidence"],[])[0], "REVISE")

    def test_reflection_confirms_evidence_and_handles_question(self):
        agent = make_agent(client=FakeClient(tool("fetch_pr_diff", {"pr_number":101}),final("101 add")))
        self.assertEqual(reflect(agent,"review",["factual"],verify_review,verbose=False)["status"], "confirmed")
        agent = make_agent(client=FakeClient(final("Which PR number?")))
        self.assertEqual(reflect(agent,"review",["factual"],verify_review,verbose=False)["status"], "needs_input")

    def test_verifier_rejects_invented_success(self):
        agent = make_agent(client=FakeClient())
        self.assertTrue(verify_review("ALL_CHECKS_PASSED; posted", agent))

    def test_verifier_accepts_truthful_non_posting(self):
        agent = make_agent(client=FakeClient())
        agent.trace = [{"action":"fetch_pr_diff","args":{"pr_number":101},"observation":"mock diff","thought":""}]
        for text in ("No review was posted.", "The review was not posted.", "I never posted a review."):
            self.assertEqual(verify_review(text, agent), [])


if __name__ == "__main__":
    unittest.main()
