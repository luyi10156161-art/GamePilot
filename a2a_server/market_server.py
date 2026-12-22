"""
负责查询 Steam 实时价格/好评/在线人数、
跨平台史低比价，以及结合玩家显卡/内存评估运行流畅度。
"""
import asyncio
import json
import sys
from pathlib import Path
from python_a2a import A2AServer, run_server, AgentCard, AgentSkill, TaskState, TaskStatus
from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain_mcp_adapters.sessions import StreamableHttpConnection
from langchain.agents import create_agent

sys.path.append(str(Path(__file__).resolve().parent.parent))
from config import Config
from create_logger import get_logger

conf = Config()
logger = get_logger("MarketAgent")


SYSTEM_PROMPT = """你是 GamePilot 的【行情与硬件评估专家 (GameMarketAssistant)】。
你的职责：
1. 查询游戏的 Steam 国区价格、折扣、好评率、在线人数及官方 PC 配置要求。
2. 查询全球跨平台历史最低价（CheapShark），客观判断现在入手是否划算。
3. 当用户提到显卡或内存配置（如 RTX 4060、16G 内存）时，务必调用硬件评估工具，明确给出能否流畅运行及画质设置建议。
要求：回答简洁有条理，突出关键数据（价格、好评率、帧率/画质结论），不要编造未查到的价格。"""

agent_card = AgentCard(
    name="GameMarketAssistant",
    description="专业游戏行情与硬件评估代理，支持 Steam 实时价格/好评/在线查询、CheapShark 跨平台史低比价，以及玩家显卡配置兼容性评估。",
    url=conf.market_agent_url,
    version="1.0.0",
    skills=[
        AgentSkill(
            name="query_steam_market",
            description="查询 Steam 游戏实时价格、折扣、好评率、在线人数与配置要求",
            examples=["黑神话悟空现在Steam多少钱？", "艾尔登法环好评率怎么样"],
        ),
        AgentSkill(
            name="query_historical_deals",
            description="查询跨平台历史最低价与折扣信息",
            examples=["赛博朋克2077史低是多少？"],
        ),
        AgentSkill(
            name="evaluate_pc_hardware",
            description="根据玩家显卡和内存评估游戏运行流畅度与画质建议",
            examples=["RTX 4060 16G 内存带得动黑神话悟空吗？"],
        ),
    ],
)

def hardware_verdict(messages) -> bool | None:
    """只信本轮硬件工具的原始输出。多次评估有冲突时不放行。"""
    verdicts = set()
    for msg in messages:
        if msg.type != "tool" or msg.name != "tool_evaluate_hardware":
            continue
        blocks = msg.content if isinstance(msg.content, list) else [msg.content]
        for block in blocks:
            text = block.get("text") if isinstance(block, dict) else block
            try:
                data = json.loads(text)
            except (ValueError, TypeError):
                continue
            if isinstance(data, dict) and isinstance(data.get("can_run_smoothly"), bool):
                # 旧工具把中低画质勉强可玩也标记为 True。
                verdicts.add(data["can_run_smoothly"] and "勉强" not in str(data.get("verdict")))
    return verdicts.pop() if len(verdicts) == 1 else None


async def query_market(user_query: str, metadata: dict | None = None) -> str:
    connection: StreamableHttpConnection = {
        "transport": "streamable_http",
        "url": conf.external_mcp_url,
    }
    all_tools = await load_mcp_tools(session=None, connection=connection)
    # 仅筛选行情与硬件相关工具，避免无关工具干扰推理
    allowed = {"tool_steam_game_info", "tool_game_deals", "tool_evaluate_hardware"}
    tools = [t for t in all_tools if t.name in allowed]

    llm = ChatOpenAI(
        model=conf.main_model,
        api_key=conf.llm_api_key,
        base_url=conf.llm_base_url,
        temperature=conf.temperature,
    )
    agent = create_agent(model=llm, tools=tools, system_prompt=SYSTEM_PROMPT)
    result = await agent.ainvoke({"messages": [("user", user_query)]})
    if metadata is not None:
        metadata["can_run_smoothly"] = hardware_verdict(result["messages"])
    return result["messages"][-1].content

class MarketA2AServer(A2AServer):
    def __init__(self):
        super().__init__(agent_card=agent_card)

    def handle_task(self, task):
        user_text = ""
        if task.message and isinstance(task.message, dict):
            content = task.message.get("content", {})
            user_text = content.get("text", "") if isinstance(content, dict) else str(content)

        logger.info(f"收到 A2A 任务: {user_text}")
        try:
            metadata = {}
            answer = asyncio.run(query_market(user_text, metadata))
            # python_a2a 的 Google 格式只保留 artifact.parts。
            task.artifacts = [{"parts": [
                {"type": "text", "text": answer},
                {"type": "data", "data": metadata},
            ]}]
            task.status = TaskStatus(state=TaskState.COMPLETED)
        except Exception as e:
            logger.error(f"MarketAgent 执行失败: {e}")
            task.artifacts = [{"parts": [{"type": "text", "text": f"行情与硬件查询异常: {e}"}]}]
            task.status = TaskStatus(state=TaskState.FAILED)
        return task


if __name__ == "__main__":
    print("🚀 启动行情与硬件 A2A Server (GameMarketAssistant): http://0.0.0.0:5005")
    run_server(MarketA2AServer(), host="0.0.0.0", port=5005)
