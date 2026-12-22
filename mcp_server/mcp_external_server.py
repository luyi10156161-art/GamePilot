"""
封装 4 个外部工具：
steam_service 实时行情/配置、
deal_service 跨平台史低比价、
hardware_service 玩家硬件兼容性评估、
search_service 联网搜索最新攻略/补丁。
"""
import os
from datetime import date
import sys
from pathlib import Path
from fastmcp import FastMCP

sys.path.append(str(Path(__file__).resolve().parent.parent))
from services.steam_service import  get_steam_game_info
from services.deal_service import get_game_deals
from services.hardware_service import evaluate_hardware_compatibility
from services.search_service import web_search_game_guides
from services.guide_updates import updated_comps

def create_external_mcp_server() -> FastMCP:
    mcp = FastMCP(
        name="GamePilotExternalMCP",
        instructions=(
            "GamePilot 统一外部 API 工具集，提供：\n"
            "1. Steam 商店实时价格、好评率、在线人数与 PC 配置要求\n"
            "2. CheapShark 跨平台历史最低价与折扣比价\n"
            "3. 玩家显卡/内存硬件兼容性评估\n"
            "4. 实时联网搜索最新游戏攻略与版本热修补丁"
        ),
    )

    @mcp.tool(
        description=(
                "查询游戏在 Steam 国区的实时售价、折扣百分比、玩家好评率、实时在线人数以及官方最低/推荐 PC 配置要求。"
                "示例参数：game_name='黑神话：悟空' 或 '艾尔登法环'。"
        )
    )
    def tool_steam_game_info(game_name:str) -> str:
        return get_steam_game_info(game_name)

    @mcp.tool(
        description=(
                "查询游戏在全球数字商店（Steam/Epic/GOG等）的当前最低价与历史最低价（美元参考），用于判断是否值得现在入手。"
                "示例参数：game_name='艾尔登法环' 或 '黑神话：悟空'。"
        )
    )
    def tool_game_deals(game_name:str) -> str:
        return get_game_deals(game_name)

    @mcp.tool(
        description=(
                "根据玩家的显卡型号和内存大小，评估能否流畅运行指定游戏，并给出画质与 DLSS/FSR 设置建议。"
                "示例参数：game_name='黑神话：悟空', gpu='RTX 4060 笔记本', ram_gb=16。"
        )
    )
    def tool_evaluate_hardware(game_name:str, gpu:str, ram_gb:int = 16) -> str:
        return evaluate_hardware_compatibility(game_name, gpu, ram_gb)

    @mcp.tool(
        description=(
            "实时联网搜索最新游戏攻略、版本热修补丁（如云顶之弈最新赛季阵容/热修）、影之刃最新实机或社区避坑评价。"
            "当内部攻略库缺少最新时效信息时调用。示例参数：query='云顶之弈 最新版本 T0 上分阵容'。"
        )
    )
    def tool_web_search_guides(query: str,max_results: int = 4) -> str:
        return web_search_game_guides(query=query, max_results=max_results)

    @mcp.tool(description="按日期、版本和阵容内容筛选云顶之弈近期攻略，保留来源。")
    def tool_recent_tft_comps(version: str = "") -> str:
        return updated_comps(date.today(), version)

    return mcp
if __name__ == "__main__":
    server = create_external_mcp_server()
    host = os.getenv("MCP_HOST", "0.0.0.0")
    port = int(os.getenv("EXTERNAL_MCP_PORT", "8002"))
    print(f"🚀 启动统一外部 MCP 服务: http://{host}:{port}/mcp")
    # 工具只需请求和响应，无需为短连接维护独立的 SSE 推送流。
    server.run(transport="streamable-http", host=host, port=port,
               stateless_http=True, json_response=True)
