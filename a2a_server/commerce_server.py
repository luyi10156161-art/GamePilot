"""
负责查询平台自营 CDKey、PBE/联机加速器、动作游戏手柄外设，
并按约定格式输出结构化商品 JSON，供前端自动渲染可下单卡片。
"""


import asyncio
import sys
from pathlib import Path
from python_a2a import A2AServer, run_server, AgentCard, AgentSkill, TaskStatus, TaskState
from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain_mcp_adapters.sessions import StreamableHttpConnection
from langchain.agents import create_agent

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import Config
from create_logger import get_logger
from core.tool_policy import require_first_tool

conf = Config()
logger = get_logger("CommerceAgent")

SYSTEM_PROMPT = """
你是 GamePilot 平台的【自营商城与增值服务顾问 (GameCommerceAssistant)】。
你的职责：
1. 调用 `tool_query_store_products` 查询平台自营的正版 CDKey、游戏加速器（如云顶 PBE 美测服双线加速）、动作游戏手柄外设。
2. 结合玩家正在关注的游戏（如黑神话推荐 CDKey/手柄，云顶推荐 PBE 加速器），给出自然、不生硬的推荐理由和立省金额。
   用户指定数量时，只为该数量的商品生成推荐和卡片。每款简述理由和价格，不重复罗列卡片参数。
3. 【极其重要】如果查到了商品，必须在回复最后附带一个严格的 JSON 代码块标记，格式如下（字段必须完整保留自工具返回值）：
[[PRODUCT_CARDS]]
[{"id": 1, "sku": "...", "category": "cdkey", "title": "...", "subtitle": "...", "original_price": 268.0, "sale_price": 238.0, "highlights": "...", "rating": 4.9}]
[[/PRODUCT_CARDS]]
"""

agent_card = AgentCard(
    name="GameCommerceAssistant",
    description="平台自营商城与增值服务代理，提供正版 CDKey 优惠、云顶/联机加速器套餐、动作游戏手柄外设推荐，并输出结构化卡片数据。",
    url=conf.commerce_agent_url,
    version="1.0.0",
    skills=[
        AgentSkill(
            name="recommend_cdkeys_and_gear",
            description="查询并推荐游戏正版 CDKey、加速器套餐与适配外设手柄",
            examples=["黑神话悟空有没有便宜的CDKey和手柄推荐？", "玩云顶美测服有什么加速器？"],
        ),
    ],
)

async def query_commerce(user_query: str) -> str:
    biz_conn: StreamableHttpConnection = {
        "transport": "streamable_http",
        "url": conf.business_mcp_url,
    }
    biz_tools = await load_mcp_tools(session=None, connection=biz_conn)
    tools = [t for t in biz_tools if t.name == "tool_query_store_products"]

    llm = ChatOpenAI(
        model=conf.main_model,
        api_key=conf.llm_api_key,
        base_url=conf.llm_base_url,
        temperature=conf.temperature,
        extra_body={"enable_thinking": False},
    )
    agent = create_agent(model=llm, tools=tools, system_prompt=SYSTEM_PROMPT,
                         middleware=[require_first_tool])
    result = await agent.ainvoke({"messages": [("user", user_query)]})
    return result["messages"][-1].content

class CommerceA2AServer(A2AServer):
    def __init__(self):
        super().__init__(agent_card=agent_card)

    def handle_task(self, task):
        user_text = ""
        if task.message and isinstance(task.message, dict):
            content = task.message.get("content", {})
            user_text = content.get("text", "") if isinstance(content, dict) else str(content)

        logger.info(f"收到 A2A 任务: {user_text}")
        try:
            answer = asyncio.run(query_commerce(user_text))
            task.artifacts = [{"parts": [{"type": "text", "text": answer}]}]
            task.status = TaskStatus(state=TaskState.COMPLETED)
        except Exception as e:
            logger.error(f"CommerceAgent 执行失败: {e}")
            task.artifacts = [{"parts": [{"type": "text", "text": f"商城查询异常: {e}"}]}]
            task.status = TaskStatus(state=TaskState.FAILED)
        return task


if __name__ == "__main__":
    print("🚀 启动商城与服务 A2A Server (GameCommerceAssistant): http://0.0.0.0:5007")
    run_server(CommerceA2AServer(), host="0.0.0.0", port=5007)

