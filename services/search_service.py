import json
import httpx
import sys
from pathlib import Path
from create_logger import get_logger

sys.path.append(str(Path(__file__).parent.parent))
from config import Config

logger = get_logger("SearchService")

# ---支持 **Tavily** 或 **博查 AI**（均有免费额度），专门用于补充《云顶之弈》最新热修补丁、《影之刃》最新资讯等时效性极强的内容。--
def web_search_game_guides(query: str, max_results: int = 4) -> str:
    """联网搜索最新游戏攻略、补丁公告或社区测评"""
    conf = Config()
    attempted = False

    # 1. 使用 Tavily API
    if conf.search_provider == "tavily" and conf.search_tavily_api_key:
        attempted = True
        try:
            resp = httpx.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": conf.search_tavily_api_key,
                    "query": query,
                    "search_depth": "basic",
                    "max_results": max_results,
                },
                timeout=12.0,
            )
            resp.raise_for_status()
            results = [
                {
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "snippet": (item.get("content") or "")[:1200],
                    "published": item.get("published_date"),
                }
                for item in resp.json().get("results", [])
            ]
            return json.dumps({"provider": "tavily", "query": query, "results": results}, ensure_ascii=False)
        except Exception as e:
            logger.warning(f"Tavily 搜索失败: {e}")

    # 2. 使用博查 AI Web Search API
    if conf.search_bocha_api_key:
        attempted = True
        try:
            resp = httpx.post(
                "https://api.bochaai.com/v1/web-search",
                headers={"Authorization": f"Bearer {conf.search_bocha_api_key}"},
                json={"query": query, "freshness": "oneMonth", "summary": True, "count": max_results},
                timeout=12.0,
            )
            resp.raise_for_status()
            payload = resp.json()
            if str(payload.get("code", 200)) != "200":
                raise ValueError(f"博查业务状态码 {payload.get('code')}")
            pages = payload["data"]["webPages"]["value"]
            results = [
                {
                    "title": p.get("name", ""),
                    "url": p.get("url", ""),
                    "snippet": (p.get("summary") or p.get("snippet") or "")[:1200],
                    "published": p.get("datePublished"),
                }
                for p in pages
            ]
            return json.dumps({"provider": "bocha", "query": query, "results": results}, ensure_ascii=False)
        except Exception as e:
            logger.warning(f"博查搜索失败: {e}")

    # 3. 未配置搜索 Key 时的优雅降级
    return json.dumps({
        "provider": "none",
        "query": query,
        "message": "联网搜索请求失败。" if attempted else "未配置可用的联网搜索服务。",
        "results": [],
    }, ensure_ascii=False)
