"""只使用协议样例测试筛选边界，不将样例当作真实搜索结果。"""
import json
import unittest
from datetime import date
from unittest.mock import Mock, patch

from services.tft_guides import recent_comps, wants_recent_comps
from services.search_service import web_search_game_guides
from core.chat_service import ChatService


TODAY = date(2026, 12, 16)
PAGE = {
    "title": "云顶S19阵容推荐", "published": "2026-12-02T12:00:00+08:00",
    "snippet": "阵容组成：测试甲、测试乙、测试丙。", "url": "https://example.org/test",
}


def search_data(*pages):
    return json.dumps({"provider": "bocha", "results": pages})


class TestTftGuides(unittest.TestCase):
    def test_route(self):
        for text in ("帮我查询云顶之奕最新阵容", "云顶当前上分阵容", "TFT latest comps"):
            self.assertTrue(wants_recent_comps(text))
        for text in ("云顶之弈慢D教学", "云顶之弈PBE最新阵容", "其他游戏最新阵容（玩家画像参考：云顶之弈）"):
            self.assertFalse(wants_recent_comps(text))

    @patch("services.tft_guides.web_search_game_guides")
    def test_provenance_and_dedup(self, search):
        search.return_value = search_data(PAGE, PAGE, dict(PAGE, url="https://example.org/copy"))
        answer = recent_comps(TODAY)
        self.assertEqual(answer.count(PAGE["url"]), 1)
        for text in ("未核实", "2026-12-02", "S19", "测试甲"):
            self.assertIn(text, answer)
        self.assertNotIn("2024", search.call_args.args[0])
        search.assert_called_once()

    @patch("services.tft_guides.web_search_game_guides")
    def test_fail_closed(self, search):
        invalid = [
            {"title": "金铲铲之战S19阵容"}, {"title": "GEN战队首发阵容"},
            {"title": "云顶之弈阵容通用模板"}, {"title": "云顶S19 PBE阵容"},
            {"title": "云顶S19阵容2024"}, {"snippet": "搜卡技巧和运营思路"},
            {"published": None}, {"published": "2026-12-17"}, {"published": "2026-11-01"},
            {"url": ""}, {"url": "javascript:void(0)"},
        ]
        search.return_value = search_data(*(dict(PAGE, **change) for change in invalid))
        answer = recent_comps(TODAY)
        self.assertIn("无法核实", answer)
        self.assertNotIn("测试甲", answer)
        self.assertEqual(search.call_count, 2)

    @patch("services.tft_guides.web_search_game_guides")
    def test_explicit_season_must_match(self, search):
        search.side_effect = [search_data(PAGE), search_data(dict(PAGE, title="云顶S18阵容推荐"))]
        answer = recent_comps(TODAY, "S18")
        self.assertIn("S18", answer)
        self.assertNotIn("S19", answer)

    @patch("services.search_service.Config")
    @patch("services.search_service.httpx.post")
    def test_provider_failure_distinct_from_no_key(self, post, config):
        config.return_value.search_provider = "bocha"
        config.return_value.search_bocha_api_key = ""
        self.assertIn("未配置", web_search_game_guides("测试"))
        post.assert_not_called()
        config.return_value.search_bocha_api_key = "test"
        post.return_value.json.return_value = {"code": 500}
        self.assertIn("请求失败", web_search_game_guides("测试"))

    def test_no_second_generation_or_es_fallback(self):
        service = ChatService.__new__(ChatService)
        service.memory = Mock()
        service.memory.get_profile.return_value = {}
        service.memory.extract_and_save_profile.return_value = {}
        service.memory.add_message.return_value = None
        service.main_llm = Mock()
        service._recognize_intent = Mock(return_value={
            "intents": ["guide"], "user_queries": {"guide": "云顶之弈 2024"},
        })
        service._call_a2a_agent = Mock(return_value=("GameGuideAssistant", "无法核实", 1, True))
        question = "帮我查询云顶之奕最新阵容"
        events = list(service.chat_stream(question))
        self.assertIn(question, service._call_a2a_agent.call_args.args[1])
        self.assertEqual([e["content"] for e in events if e["type"] == "token"], ["无法核实"])
        self.assertEqual(events[-1]["type"], "done")
        service.main_llm.stream.assert_not_called()
        saved = service.memory.add_message.call_args
        self.assertEqual(saved.args, ("assistant", "无法核实"))
        self.assertIsNone(saved.kwargs["session_id"])
        self.assertEqual(saved.kwargs["meta"]["cards"], [])
        self.assertEqual(saved.kwargs["meta"]["traces"], [e for e in events if e["type"] == "trace"])
