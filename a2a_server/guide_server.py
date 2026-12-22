"""
同时连接内部业务 MCP（ES 混合检索 RAG）和统一外部 MCP（实时联网搜索）。
"""

import asyncio
from datetime import date
import sys
from pathlib import Path
from python_a2a import A2AServer, run_server, AgentCard, AgentSkill, TaskStatus, TaskState
from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain_mcp_adapters.sessions import StreamableHttpConnection, create_session
from  langchain.agents import create_agent

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import Config
from create_logger import get_logger
from core.tool_policy import require_first_tool
from services.tft_guides import requested_version, wants_recent_comps

conf = Config()
logger = get_logger("GuideAgent")

SYSTEM_PROMPT = """
你是 GamePilot 的【资深游戏攻略与配装专家 (GameGuideAssistant)】，精通《黑神话：悟空》《影之刃》《云顶之弈》及主流 PC 游戏。
工具调用策略（双 MCP 协同）：
1. 优先调用内部知识库工具 `tool_search_internal_guides`（基于 ES BM25 + 向量混合检索 RAG）获取高质量结构化攻略、Boss 逃课打法、技能链配装或云顶通用运营模板。
2. 当用户询问“最新版本热修补丁、刚上线的新赛季/PBE改动”或内部攻略库未覆盖的游戏时，补充调用外部联网搜索工具 `tool_web_search_guides`。
3. 回答要紧密结合玩家的操作水平（如“手残党/逃课流”优先强调容错与保命技巧），分步骤给出清晰可执行的方案。
4. 只摘录工具返回的相关步骤，默认给 3～5 条短句，保留适用版本。不得自行添加机制、数值或装备。用户要求详细时再展开，无依据就说明没查到。
"""

agent_card = AgentCard(
    name="GameGuideAssistant",
    description="双 MCP 攻略与配装专家代理：融合内部 ES 混合检索 RAG 攻略库与外部实时联网搜索，提供 Boss 打法、心法技能链配装、云顶之弈阵容与版本补丁攻略。",
    url=conf.guide_agent_url,
    version="1.0.0",
    skills=[
        AgentSkill(
            name="search_boss_and_build_guides",
            description="通过 ES 混合检索 RAG 查询《黑神话：悟空》《影之刃》《云顶之弈》的 Boss 逃课打法、配装与阵容",
            examples=["手残打不过黑神话虎先锋怎么办", "影之刃绝影新手技能链和心法推荐"],
        ),
        AgentSkill(
            name="search_latest_meta_and_patches",
            description="联网检索最新版本的游戏热修补丁、云顶之弈 T0 阵容与社区攻略",
            examples=["云顶之弈最新版本什么阵容上分稳？"],
        ),
    ],
)

async def query_guide(user_query: str) -> str:
    # 双 MCP 连接配置：同时挂载内部业务 MCP (ES RAG) 与 外部 MCP (联网搜索)
    biz_conn: StreamableHttpConnection = {
        "transport": "streamable_http",
        "url": conf.business_mcp_url,
    }
    ext_conn: StreamableHttpConnection = {
        "transport": "streamable_http",
        "url": conf.external_mcp_url,
    }

    # 通用 ES 模板没有补丁依据，时效阵容直接取可追溯的外部结果。
    if wants_recent_comps(user_query):
        question = user_query.split("（玩家画像参考：")[0].split("【玩家画像】")[0]
        version = requested_version(question)
        async with create_session(ext_conn) as session:
            await session.initialize()
            response = await session.call_tool(
                "tool_recent_tft_comps", {"version": version}
            )
            if response.isError or not response.content:
                raise RuntimeError("云顶阵容检索工具调用失败")
            return response.content[0].text

    biz_tools = await load_mcp_tools(session=None, connection=biz_conn)
    ext_tools = await load_mcp_tools(session=None, connection=ext_conn)

    selected_tools = (
            [t for t in biz_tools if t.name == "tool_search_internal_guides"]
                      +
            [t for t in ext_tools if t.name == "tool_web_search_guides"]
    )
    llm = ChatOpenAI(
        model=conf.main_model,
        api_key=conf.llm_api_key,
        base_url=conf.llm_base_url,
        temperature=conf.temperature,
        extra_body={"enable_thinking": False},
    )
    prompt = SYSTEM_PROMPT + (
        f"今天是 {date.today()}。查询近期攻略必须联网，不要自行添加旧年份。"
        "保留来源链接、发布日期和适用版本。无有效依据时明确说无法核实，"
        "通用攻略不得标记为最新版本或当前 T0。"
    )
    agent = create_agent(model=llm, tools=selected_tools, system_prompt=prompt,
                         middleware=[require_first_tool])
    result = await agent.ainvoke({"messages": [("user", user_query)]})
    return result["messages"][-1].content

class GuideA2AServer(A2AServer):
    def __init__(self):
        super().__init__(agent_card=agent_card)

    def handle_task(self, task):
        user_text = ""
        if task.message and isinstance(task.message, dict):
            content = task.message.get("content", {})
            user_text = content.get("text", "") if isinstance(content, dict) else str(content)

        logger.info(f"收到 A2A 任务: {user_text}")
        try:
            answer = asyncio.run(query_guide(user_text))
            task.artifacts = [{"parts": [{"type": "text", "text": answer}]}]
            task.status = TaskStatus(state=TaskState.COMPLETED)
        except Exception as e:
            logger.error(f"GuideAgent 执行失败: {e}")
            task.artifacts = [{"parts": [{"type": "text", "text": f"攻略检索异常: {e}"}]}]
            task.status = TaskStatus(state=TaskState.FAILED)
        return task


if __name__ == "__main__":
    print("🚀 启动攻略与配装 A2A Server (GameGuideAssistant - 双 MCP): http://0.0.0.0:5006")
    run_server(GuideA2AServer(), host="0.0.0.0", port=5006)
