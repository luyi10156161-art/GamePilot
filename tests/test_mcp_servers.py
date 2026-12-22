import asyncio
from fastmcp import Client


async def main():
    print("--- 1. 验证外部 MCP (:8002) ---")
    async with Client("http://127.0.0.1:8002/mcp") as ext_client:
        tools = await ext_client.list_tools()
        print("外部 MCP 工具列表:", [t.name for t in tools])
        hw = await ext_client.call_tool(
            "tool_evaluate_hardware",
            {"game_name": "黑神话：悟空", "gpu": "RTX 4060", "ram_gb": 16},
        )
        print("硬件评估结果:", hw)

    print("\n--- 2. 验证内部业务 MCP (:8005) ---")
    async with Client("http://127.0.0.1:8005/mcp") as biz_client:
        tools = await biz_client.list_tools()
        print("内部业务 MCP 工具列表:", [t.name for t in tools])
        rag = await biz_client.call_tool(
            "tool_search_internal_guides",
            {"query": "绝影新手技能链和轮椅流", "game_name": "影之刃", "top_k": 2},
        )
        print("ES 混合检索结果:", str(rag)[:400], "...")


if __name__ == "__main__":
    asyncio.run(main())