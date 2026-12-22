"""
封装自有核心资产：
es_rag_service ES 混合检索攻略库 RAG
commerce_service MySQL 自营商城（CDKey / 加速器 / 游戏外设）。
"""
import os
import sys
from pathlib import Path
from fastmcp import FastMCP

sys.path.append(str(Path(__file__).resolve().parent.parent))
from services.es_rag_service import ESHybridRAGService
from services.commerce_service import query_products

def create_business_mcp_server():
    rag_service = ESHybridRAGService()

    mcp = FastMCP(
        name="GamePilotBusinessMCP",
        instructions=(
            "GamePilot 内部业务微服务 MCP，提供：\n"
            "1. Elasticsearch 混合检索攻略知识库（BM25 + Dense Vector + RRF），重点覆盖《黑神话：悟空》《影之刃》《云顶之弈》\n"
            "2. 平台自营商品库查询（正版 CDKey、PBE/联机加速器、动作游戏手柄外设）"
        ),
    )

    @mcp.tool(
        description=(
                "在平台内部精选攻略知识库中执行 ES 混合检索（BM25 关键词 + 向量语义 + RRF 融合排序），"
                "精准召回《黑神话：悟空》《影之刃》《云顶之弈》的 Boss 逃课打法、技能链心法配装、云顶上分阵容。"
                "game_name 可填游戏名。查特定版本可传 season（如 S19）或 patch（如 19.2），"
                "只使用有明确依据的版本号，查询不到时不要推测。top_k 默认 3。"
        )
    )
    def tool_search_internal_guides(
            query: str,
            game_name: str = "",
            top_k: int = 3,
            season: str = "",
            patch: str = "",
    )->str:
        return rag_service.hybrid_search(query,
            game_name=game_name,
            top_k=top_k, season=season, patch=patch
        )

    @mcp.tool(
        description=(
                "查询平台自营商品库，支持按游戏名、类别或关键词筛选。返回包含商品 id、标题、原价、折后价、卖点的 JSON，供前端渲染购买卡片。"
                "参数说明：game_name 如 '黑神话' / '影之刃' / '云顶之弈'；"
                "category 仅支持 'cdkey'（正版激活码）、'accelerator'（游戏加速器）、'peripheral'（手柄外设）或留空表示全部；"
                "keyword 可选关键词如 '手柄' / 'PBE' / '豪华版'。"
        )
    )
    def tool_query_store_products(
            game_name: str = "",
            category: str = "",
            keyword: str = "",
            limit: int = 5,
    ) -> str:
        return query_products(
            game_name=game_name,
            category=category,
            keyword=keyword,
            limit=limit
        )

    return mcp

if __name__ == "__main__":
    server = create_business_mcp_server()
    host = os.getenv("MCP_HOST", "0.0.0.0")
    port = int(os.getenv("BUSINESS_MCP_PORT", "8005"))
    print(f"🚀 启动内部 MCP 服务: http://{host}:{port}/mcp")
    # 工具只需请求和响应，无需为短连接维护独立的 SSE 推送流。
    server.run(transport="streamable-http", host=host, port=port,
               stateless_http=True, json_response=True)
