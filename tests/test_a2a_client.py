"""离线验证 A2A 协议和错误处理，不调用模型或数据库。"""
import unittest
from unittest.mock import Mock, patch

import requests

from core.a2a_client import send_task


class TestTaskClient(unittest.TestCase):
    @patch("core.a2a_client.requests.post")
    def test_single_submission(self, post):
        def respond(url, **kwargs):
            self.assertEqual(url, "http://localhost:5006/a2a/tasks/send")
            self.assertEqual(kwargs["timeout"], (5, 120))
            self.assertFalse(kwargs["allow_redirects"])
            task = kwargs["json"]
            self.assertEqual(task["message"]["content"]["text"], "协议测试")
            response = Mock()
            response.json.return_value = {
                "id": task["id"], "status": {"state": "completed"},
                "artifacts": [{"parts": [{"type": "text", "text": "ok"}]}],
            }
            return response

        post.side_effect = respond
        for suffix in ("", "/a2a/"):
            post.reset_mock()
            self.assertEqual(send_task("http://localhost:5006" + suffix, "协议测试"), "ok")
            post.assert_called_once()

    @patch("core.a2a_client.requests.post", side_effect=requests.ReadTimeout)
    def test_timeout_does_not_resubmit(self, post):
        with self.assertRaises(requests.ReadTimeout):
            send_task("http://localhost:5006", "协议测试")
        post.assert_called_once()

    @patch("core.a2a_client.requests.post")
    def test_reject_invalid_results(self, post):
        text = [{"parts": [{"type": "text", "text": "ok"}]}]
        cases = [
            ("failed", False, text, "状态为 failed"),
            ("completed", False, [], "未返回文本"),
            ("completed", True, text, "ID 不匹配"),
        ]
        for state, wrong_id, artifacts, reason in cases:
            with self.subTest(reason=reason):
                post.return_value.json.side_effect = lambda: {
                    "id": "other" if wrong_id else post.call_args.kwargs["json"]["id"],
                    "status": {"state": state}, "artifacts": artifacts,
                }
                with self.assertRaisesRegex(ValueError, reason):
                    send_task("http://localhost:5006", "协议测试")
