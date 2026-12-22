"""离线验证版本边界、缓存与增量更新，不向项目 ES 写入样例。"""
import unittest
from datetime import date, datetime, timezone
from unittest.mock import Mock, patch

from services.es_rag_service import ESHybridRAGService
from services.guide_updates import cached_guides, matches, parse_patch, refresh, store_guide
from services.tft_guides import requested_version, versions


class TestGuideUpdates(unittest.TestCase):
    def setUp(self):
        self.today = date(2026, 12, 16)
        self.now = datetime(2026, 12, 16, 9, tzinfo=timezone.utc)
        self.note = dict(patch="19.2", published="2026-12-15")
        self.item = dict(url="https://example.org/test", title="测试", quotes=["样例"],
                         version="S19", season="S19", patch="", published="2026-12-02")
        self.rag = Mock(index="offline")

    def test_official_card_order_and_dates(self):
        def card(number, day):
            return (f'<a href="/en-us/news/game-updates/teamfight-tactics-patch-19-{number}">'
                    f'<time dateTime="{day}T19:00:00Z"></time></a>')
        html = card(1, "2026-12-01") + card(3, "2026-12-20") + card(2, "2026-12-15")
        self.assertEqual(parse_patch(html, self.today)["patch"], "19.2")
        self.assertIsNone(parse_patch(card(1, "2026-11-01"), self.today))
        self.assertIsNone(parse_patch("<html>no cards</html>", self.today))

    def test_version_parsing(self):
        self.assertEqual(versions("云顶S19 19.2版本"), ("S19", "19.2"))
        self.assertEqual(versions("S19 补丁19.1 对比 19.2版本"), ("S19", ""))
        self.assertEqual(requested_version("云顶S19.5最新阵容"), "S19.5")
        self.assertEqual(requested_version("云顶 12.16 最新阵容"), "")
        self.assertEqual(requested_version("19.2b"), "19.2b")

    def test_season_and_old_article_do_not_confirm_patch(self):
        self.assertFalse(matches(self.item, self.note))
        self.assertFalse(matches(dict(self.item, patch="19.2"), self.note))
        new = dict(self.item, patch="19.2", published="2026-12-16")
        self.assertTrue(matches(new, self.note))
        self.assertFalse(matches(dict(new, season="S18"), self.note))
        self.assertFalse(matches(dict(new, patch="19.2b"), self.note))

    def test_no_duplicate_embedding_or_overwrite_across_versions(self):
        get = self.rag.es.options.return_value.get
        get.return_value = {"found": False}
        store_guide(self.rag, self.item, "19.2", self.now)
        first = self.rag.es.index.call_args.kwargs["document"]
        self.assertEqual(first["patch"], "")
        get.return_value = {"found": True, "_source": first}
        store_guide(self.rag, self.item, "19.2", self.now)
        self.rag._embed_query.assert_called_once()
        self.rag.es.update.assert_called_once()
        store_guide(self.rag, dict(self.item, quotes=["修改后的样例"]), "19.2", self.now)
        self.assertEqual(self.rag.es.index.call_args.kwargs["id"], first["doc_id"])
        get.return_value = {"found": False}
        store_guide(self.rag, dict(self.item, patch="19.2"), "19.2", self.now)
        self.assertNotEqual(self.rag.es.index.call_args.kwargs["id"], first["doc_id"])

    def test_cache_bound_to_patch_and_time(self):
        self.rag.es.search.return_value = {"hits": {"hits": []}}
        cached_guides(self.rag, self.now, self.today, "19.2")
        filters = self.rag.es.search.call_args.kwargs["query"]["bool"]["filter"]
        self.assertIn({"term": {"checked_patch": "19.2"}}, filters)
        self.assertIn("2026-12-16T03:00:00+00:00", str(filters))

    @patch("services.guide_updates.search_comps")
    @patch("services.guide_updates.cached_guides")
    def test_cache_hit_force_refresh_and_explicit_version(self, cached, search):
        cached.return_value = [self.item]
        refresh(self.rag, self.today, self.note, "", False)
        search.assert_not_called()
        search.return_value = ([], "")
        refresh(self.rag, self.today, self.note, "", True)
        self.assertEqual([c.args[1:] for c in search.call_args_list], [("19.2",), ()])
        search.reset_mock()
        refresh(self.rag, self.today, self.note, "19.1", False)
        search.assert_called_once_with(self.today, "19.1")

    def test_both_retrievers_filter_before_fusion(self):
        self.rag._normalize_game_filter.return_value = "云顶之弈"
        self.rag.es.search.return_value = {"hits": {"hits": []}}
        ESHybridRAGService.hybrid_search(self.rag, "测试", season="s19", patch="19.2")
        bm, vec = [c.kwargs["body"] for c in self.rag.es.search.call_args_list]
        filters = bm["query"]["bool"]["filter"]
        self.assertEqual(filters, vec["knn"]["filter"]["bool"]["filter"])
        self.assertIn({"term": {"season": "S19"}}, filters)
        self.assertIn({"term": {"patch": "19.2"}}, filters)
