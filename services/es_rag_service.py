import json
from elasticsearch import Elasticsearch
from openai import OpenAI
from config import Config
from create_logger import get_logger

logger = get_logger("ESHybridRAG")

GUIDE_FIELDS = {
    "season": {"type": "keyword"},
    "patch": {"type": "keyword"},
    "source_url": {"type": "keyword", "index": False},
    "published": {"type": "date"},
    "updated_at": {"type": "date"},
    "content_hash": {"type": "keyword"},
    "checked_patch": {"type": "keyword"},
}

class ESHybridRAGService:
    """基于 Elasticsearch 8.12 的 BM25 + Dense Vector + RRF 混合检索 RAG 服务。"""

    def __init__(self):
        self.conf = Config()
        self.es = Elasticsearch(self.conf.es_url, request_timeout=5, max_retries=0)
        self.emb_client = OpenAI(
            api_key=self.conf.embedding_api_key,
            base_url=self.conf.embedding_base_url
        )
        self.index = self.conf.es_guide_index

    def _embed_query(self, query: str) -> list[float]:
        """调用 Embedding 模型，将用户的自然语言查询转换为指定维度的稠密向量。"""
        resp = self.emb_client.embeddings.create(
            model=self.conf.embedding_model,
            input=query,
            dimensions=self.conf.embedding_dims,
        )
        # 返回第一条输入文本对应的向量列表
        return resp.data[0].embedding

    def hybrid_search(
            self,
            query: str,
            game_name: str = "",
            top_k: int = 3,
            rrf_k: int = 60,
            bm25_weight: float = 1.0,
            vector_weight: float = 1.0,
            season: str = "",
            patch: str = "",
    ) -> str:
        """
        执行双路召回 + RRF 融合排序：
        1) BM25 路：精确命中 Boss名、心法名、羁绊名、装备名
        2) kNN 向量路：语义理解口语化描述（如“血池老虎”“手残逃课轮椅”）
        3) RRF 融合：score = w1/(k+rank_bm25) + w2/(k+rank_vec)

        参数说明:
            query: 用户查询词
            game_name: 游戏名称（用于前置过滤，提升检索精度）
            top_k: 最终返回的最相关攻略数量
            rrf_k: RRF 算法的平滑常数（默认 60，用于抑制头部极高排名的权重倾斜）
            bm25_weight: BM25 关键词检索路的权重
            vector_weight: kNN 向量语义检索路的权重
        返回:
            JSON 格式的检索结果字符串
        """

        # 单路召回数量通常设为最终 top_k 的数倍（且不低于 10），以保证融合时有充足的候选池
        recall_size = max(top_k * 3, 10)
        # 将用户输入的游戏名归一化为索引中存储的标准名称
        game_filter = self._normalize_game_filter(game_name)
        filters = [{"term": {key: value}} for key, value in (
            ("game_name", game_filter), ("season", season.upper()), ("patch", patch)
        ) if value]
        # 普通搜索不混入历史联网快照。显式指定版本时才召回这些资料。
        if not (season or patch):
            filters.append({"bool": {"must_not": [{"term": {"category": "tft_web"}}]}})

        # ---- 路 1：BM25 关键词检索 ----
        # 使用 multi_match 进行多字段加权匹配，标题权重最高(^3)，其次是标签(^2.5)和难度(^1.5)
        bm25_must = {
            "multi_match": {
                "query": query,
                "fields": ["title^3", "tags^2.5", "difficulty_tag^1.5", "content"],
                "type": "best_fields",
            }
        }
        bm25_body = {
            "size": recall_size,
            # 排除高维向量字段以减少网络传输开销
            "_source": {"excludes": ["content_vector"]},
            "query": {
                "bool": {
                    "must": [bm25_must],
                    # 若指定了有效游戏名，则添加精确词项过滤（filter 不参与相关性算分，可利用缓存加速）
                    "filter": filters,
                }
            },
        }
        # 执行 BM25 搜索并提取命中的文档列表
        bm25_hits = self.es.search(index=self.index, body=bm25_body)["hits"]["hits"]

        # ---- 路 2：ES 原生 kNN 向量语义检索 ----
        # 获取查询语句的语义向量
        query_vec = self._embed_query(query)
        knn_clause = {
            "field": "content_vector",
            "query_vector": query_vec,
            "k": recall_size,
            # 每个分片上检索的候选向量数，通常设为 k 的数倍以平衡召回率与性能
            "num_candidates": max(recall_size * 4, 40),
        }
        # ES 8.x 原生支持在 kNN 检索内部进行前置过滤（Pre-filtering）
        if filters:
            knn_clause["filter"] = {"bool": {"filter": filters}}

        vec_body = {
            "size": recall_size,
            "_source": {"excludes": ["content_vector"]},
            "knn": knn_clause,
        }
        # 执行向量近似最近邻搜索
        vec_hits = self.es.search(index=self.index, body=vec_body)["hits"]["hits"]

        # ---- 路 3：应用层 RRF（倒数排名融合） ----
        # 使用字典以文档 ID 为键，合并两路召回的文档并累加 RRF 分数
        fused: dict[str, dict] = {}

        # 遍历 BM25 召回结果（排名 rank 从 1 开始）
        for rank, hit in enumerate(bm25_hits, start=1):
            doc_id = hit["_id"]
            if doc_id not in fused:
                fused[doc_id] = {
                    "doc_id": doc_id,
                    "source": hit["_source"],
                    "bm25_rank": rank,
                    "vector_rank": None,
                    "rrf_score": 0.0,
                }
            fused[doc_id]["bm25_rank"] = rank
            # 累加 BM25 路的倒数排名得分
            fused[doc_id]["rrf_score"] += bm25_weight / (rrf_k + rank)

        # 遍历 kNN 向量召回结果（排名 rank 从 1 开始）
        for rank, hit in enumerate(vec_hits, start=1):
            doc_id = hit["_id"]
            if doc_id not in fused:
                fused[doc_id] = {
                    "doc_id": doc_id,
                    "source": hit["_source"],
                    "bm25_rank": None,
                    "vector_rank": rank,
                    "rrf_score": 0.0,
                }
            fused[doc_id]["vector_rank"] = rank
            # 累加向量检索路的倒数排名得分（若两路均命中，则分数叠加，排名大幅靠前）
            fused[doc_id]["rrf_score"] += vector_weight / (rrf_k + rank)

        # 按融合后的 rrf_score 降序排列，截取前 top_k 条结果
        ranked = sorted(fused.values(), key=lambda x: x["rrf_score"], reverse=True)[:top_k]

        # 组装结构化返回数据
        results = []
        for item in ranked:
            src = item["source"]
            results.append({
                "doc_id": item["doc_id"],
                "game_name": src.get("game_name"),
                "title": src.get("title"),
                "category": src.get("category"),
                "difficulty_tag": src.get("difficulty_tag"),
                "version": src.get("version"),
                **{key: src.get(key) for key in
                   ("season", "patch", "source_url", "published", "updated_at")},
                "content": src.get("content"),
                # 保留检索元数据，方便后续调试、评估或展示召回来源
                "retrieval_meta": {
                    "bm25_rank": item["bm25_rank"],
                    "vector_rank": item["vector_rank"],
                    "rrf_score": round(item["rrf_score"], 5),
                },
            })

        logger.info(f"ES 混合检索完成 | query='{query}' | filter='{game_filter}' | 召回 {len(results)} 条")
        # 序列化为 JSON 字符串返回（ensure_ascii=False 保证中文正常输出）
        return json.dumps({"query": query, "game_filter": game_filter, "guides": results}, ensure_ascii=False)

    @staticmethod
    def _normalize_game_filter(game_name: str) -> str:
        """将模糊或别称的游戏名称映射为 ES 索引中存储的标准游戏全称。"""
        if not game_name:
            return ""
        if "黑神话" in game_name or "悟空" in game_name:
            return "黑神话：悟空"
        if "影之刃" in game_name:
            return "影之刃"
        if "云顶" in game_name or "tft" in game_name.lower() or "金铲铲" in game_name:
            return "云顶之弈"
        # 未匹配到已知游戏时返回空字符串，触发全库检索
        return ""
