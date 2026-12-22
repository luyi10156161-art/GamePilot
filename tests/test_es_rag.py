import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))
from services.es_rag_service import ESHybridRAGService
from services.hardware_service import evaluate_hardware_compatibility
from services.commerce_service import query_products


if __name__ == "__main__":
    rag = ESHybridRAGService()
    print("=== 1. 测试 ES 混合检索 RAG（口语化查询，不含'虎先锋'三个字） ===")
    res = json.loads(rag.hybrid_search("手残党打不过第二章血池里那只老虎，怎么逃课？", game_name="黑神话"))
    for g in res["guides"]:
        print(f"标题: {g['title']} | 元数据: {g['retrieval_meta']}")

    print("\n=== 2. 测试硬件评估 ===")
    print(evaluate_hardware_compatibility("黑神话：悟空", "RTX 4060 笔记本", 16))

    print("\n=== 3. 测试商城查询 ===")
    print(query_products(game_name="黑神话", limit=3))