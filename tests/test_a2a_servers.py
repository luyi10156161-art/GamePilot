import unittest
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))
from a2a_server.market_server import agent_card as market_card
from a2a_server.guide_server import agent_card as guide_card
from a2a_server.commerce_server import agent_card as commerce_card
from config import Config
from core.a2a_client import send_task


class TestAgentCards(unittest.TestCase):
    """零依赖单元测试：验证三个 A2A AgentCard 定义正确"""

    def test_cards(self):
        self.assertEqual(market_card.name, "GameMarketAssistant")
        self.assertEqual(guide_card.name, "GameGuideAssistant")
        self.assertEqual(commerce_card.name, "GameCommerceAssistant")
        self.assertGreaterEqual(len(market_card.skills), 3)
        self.assertGreaterEqual(len(guide_card.skills), 2)


if __name__ == "__main__":
    # 1. 运行 AgentCard 单测
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestAgentCards)
    unittest.TextTestRunner(verbosity=2).run(suite)

    # 2. 使用与主程序相同的任务接口（需启动攻略服务和两个 MCP）
    print("\n--- 测试 GuideAgent (双 MCP + ES RAG) ---")
    print(send_task(Config().guide_agent_url, "我手残党打不过黑神话血池里那只老虎，给个稳健逃课打法"))
