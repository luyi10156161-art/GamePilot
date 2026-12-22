import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from python_a2a import Task, TaskState, TaskStatus

from a2a_server.market_server import hardware_verdict
from core.a2a_client import send_task
from core.chat_service import ChatService


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.service = ChatService.__new__(ChatService)
        self.service.memory = Mock()
        self.service.memory.get_profile.return_value = {
            "gpu": "4070", "ram": "32G", "play_style": "新手",
            "favorite_games": "云顶", "current_progress": "虎先锋",
        }
        self.service.memory.extract_and_save_profile.return_value = {}
        self.service.memory.add_message.return_value = None
        self.service.main_llm = Mock()
        self.service.main_llm.stream.return_value = [SimpleNamespace(content="回答")]
        self.calls = {}
        self.verdict = False

        def call(intent, question, *, metadata=None):
            self.calls[intent] = question
            if metadata is not None:
                metadata["can_run_smoothly"] = self.verdict
            return intent, "评估", 0.1, True

        self.service._call_a2a_agent = call

    def ask(self, **route):
        self.service._recognize_intent = Mock(return_value=route)
        return list(self.service.chat_stream("影之刃"))

    def test_mixed_intents_and_profile_scope(self):
        self.ask(intents=["out_of_scope", "market"], memory_reply="没提过暗号", follow_up_message="追问")
        self.assertIn("4070", self.calls["market"])
        prompt = self.service.main_llm.stream.call_args.args[0][1][1]
        self.assertIn("没提过暗号", prompt)
        for text in [self.calls["market"], prompt]:
            for unrelated in ("虎先锋", "新手", "云顶"):
                self.assertNotIn(unrelated, text)

    def test_only_gated_branch_skipped(self):
        events = self.ask(intents=["market", "guide", "commerce"], requires_smooth=["commerce"])
        self.assertEqual(set(self.calls), {"market", "guide"})
        self.assertIn("新手", self.calls["guide"])
        self.assertNotIn("4070", self.calls["guide"])
        self.assertTrue(any("跳过商城" in e.get("detail", "") for e in events))
        self.assertFalse(any(e["type"] == "cards" for e in events))

    def test_missing_verdict(self):
        self.verdict = None
        events = self.ask(intents=["market", "commerce"], requires_smooth=["commerce"])
        self.assertNotIn("commerce", self.calls)
        self.assertTrue(any("未能确认" in e.get("detail", "") for e in events))

    def test_high_and_unconditional(self):
        self.verdict = True
        self.ask(intents=["market","commerce"], requires_smooth=["commerce"])
        self.assertIn("前置评估", self.calls["commerce"])
        self.calls.clear()
        self.verdict = False
        self.ask(intents=["market","commerce"], has_dependency=True)
        self.assertIn("commerce", self.calls)

    def test_tool_messages(self):
        def tool(value, verdict="流畅"):
            raw = json.dumps(dict(can_run_smoothly=value, verdict=verdict))
            return SimpleNamespace(type="tool", name="tool_evaluate_hardware", content=[{"type":"text","text":raw}])
        self.assertIsNone(hardware_verdict([]))
        self.assertIsNone(hardware_verdict([tool("true")]))
        self.assertIsNone(hardware_verdict([tool(True), tool(False)]))
        self.assertIs(hardware_verdict([tool(True, "勉强可玩")]), False)
        self.assertIs(hardware_verdict([tool(True)]), True)

    @patch("core.a2a_client.requests.post")
    def test_google_a2a_preserves_decision(self, post):
        def reply(url, **kwargs):
            task = Task(id=kwargs["json"]["id"], status=TaskStatus(state=TaskState.COMPLETED))
            task.artifacts = [{"parts": [
                {"type": "text", "text": "硬件评估"},
                {"type": "data", "data": {"can_run_smoothly": False}},
            ]}]
            response = Mock()
            response.json.return_value = task.to_google_a2a()
            return response
        post.side_effect = reply
        data = {}
        self.assertEqual(send_task("http://localhost:5005", "测试", metadata=data), "硬件评估")
        self.assertIs(data["can_run_smoothly"], False)
