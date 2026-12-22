import json
import re
import httpx
from create_logger import get_logger

logger = get_logger("steam_service")

# 热门游戏 AppID 快捷映射（减少一次搜索请求并提升中文命中率）
KNOWN_APPIDS = {
    "黑神话：悟空": 2358720,
    "黑神话悟空": 2358720,
    "黑神话": 2358720,
    "black myth: wukong": 2358720,
    "艾尔登法环": 1245620,
    "老头环": 1245620,
    "elden ring": 1245620,
    "赛博朋克2077": 1091500,
    "cyberpunk 2077": 1091500,
    "只狼": 814380,
    "怪物猎人：世界": 582010,
    "博德之门3": 1086940,
}

# 网络不可达或非 Steam 独占游戏时的本地兜底数据（保证演示永不崩溃）
FALLBACK_GAMES = {
    "黑神话：悟空": {
        "name": "黑神话：悟空 (Black Myth: Wukong)",
        "appid": 2358720,
        "price": "¥268.00",
        "discount_percent": 0,
        "review_summary": "好评如潮 (96% 好评)",
        "current_players": "约 45,000+",
        "min_gpu": "GTX 1060 6GB / RX 580",
        "rec_gpu": "RTX 2060 / RX 5700 XT",
        "min_ram_gb": 16,
        "source": "fallback_cache",
    },
    "影之刃": {
        "name": "影之刃系列 / 影之刃零 (Phantom Blade Zero)",
        "appid": None,
        "price": "PC/主机端参考价 ¥248.00（以官方发售为准）",
        "discount_percent": 0,
        "review_summary": "动作玩家高度关注",
        "current_players": "N/A",
        "min_gpu": "RTX 2060",
        "rec_gpu": "RTX 3070 / RTX 4060 Ti",
        "min_ram_gb": 16,
        "source": "fallback_cache",
    },
    "云顶之弈": {
        "name": "云顶之弈 (Teamfight Tactics)",
        "appid": None,
        "price": "免费游玩（拳头客户端 / WeGame，非 Steam 平台）",
        "discount_percent": 0,
        "review_summary": "热门策略自走棋网游",
        "current_players": "百万级日活",
        "min_gpu": "核显 / GTX 750 Ti",
        "rec_gpu": "GTX 1050 Ti 及以上",
        "min_ram_gb": 8,
        "source": "fallback_cache",
    },
}

def _strip_html(raw: str) -> str: #清洗网页上的数据
    return  re.sub(r'<[^>]+>', " ",raw or " ").replace("\r"," ").replace("\n"," ").strip()

# 把玩家输入的游戏名转换成 Steam 唯一数字编号
def search_steam_appid(game_name: str) -> int | None:
    key = game_name.strip().lower()
    for k, appid in KNOWN_APPIDS.items():
        if k.lower() in key or key in k.lower():
            return appid
    try:
        url = "https://store.steampowered.com/api/storesearch/"
        resp = httpx.get(url, params={"term": game_name, "l": "schinese", "cc": "CN"}, timeout=8.0)
        resp.raise_for_status()
        items = resp.json().get("items", [])
        if items:
            return items[0]["id"]
    except Exception as e:
        logger.warning(f"Steam storesearch 失败: {e}")
    return None

def get_steam_game_info(game_name: str) -> str:
    """查询 Steam 游戏实时价格、好评率、在线人数及 PC 配置要求，返回 JSON 字符串。"""
    # 针对非 Steam 平台游戏（如云顶之弈）直接返回准确说明
    for fb_key, fb_data in FALLBACK_GAMES.items():
        if fb_key in game_name and fb_data["appid"] is None:
            return json.dumps(fb_data, ensure_ascii=False)

    appid = search_steam_appid(game_name)
    if not appid:
        return json.dumps({"error": f"未在 Steam 找到游戏《{game_name}》，请检查名称或改用英文名。"}, ensure_ascii=False)

    try:
        with httpx.Client(timeout=8.0) as client:
            # 1. 商品详情（价格 + 配置要求）
            detail_resp = client.get(
                "https://store.steampowered.com/api/appdetails",
                params={"appids": appid, "cc": "cn", "l": "schinese"},
            )
            detail_json = detail_resp.json().get(str(appid), {})
            if not detail_json.get("success"):
                raise ValueError("Steam appdetails 返回 success=false")

            data = detail_json["data"]
            price_overview = data.get("price_overview", {})
            price_str = "免费游玩" if data.get("is_free") else price_overview.get("final_formatted", "暂无报价")
            discount = price_overview.get("discount_percent", 0)
            pc_req = data.get("pc_requirements", {})

            # 2. 玩家评价摘要（单独容错，避免 appreviews 302 空响应导致已拿到的实时价格被丢弃）
            review_text = "未知"
            try:
                rev_resp = client.get(
                    f"https://store.steampowered.com/appreviews/{appid}",
                    params={"json": 1, "language": "all", "purchase_type": "all"},
                )
                if rev_resp.status_code == 200 and rev_resp.content.strip():
                    rev_summary = rev_resp.json().get("query_summary", {})
                    total_pos = rev_summary.get("total_positive", 0)
                    total_rev = rev_summary.get("total_reviews", 0)
                    pos_rate = f"{round(total_pos / total_rev * 100, 1)}%" if total_rev > 0 else "未知"
                    review_text = f"{rev_summary.get('review_score_desc', '未知')} ({pos_rate} 好评，共 {total_rev} 条)"
            except Exception as rev_err:
                logger.warning(f"Steam appreviews 获取失败，回退 appdetails 评价总数: {rev_err}")
            if review_text == "未知":
                rec_total = (data.get("recommendations") or {}).get("total")
                review_text = f"Steam 累计 {rec_total} 条评测（好评率摘要接口 302 未返回）" if rec_total else "好评率接口暂未返回"

            # 3. 实时在线人数（单独容错）
            players = "未知"
            try:
                online_resp = client.get(
                    "https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/",
                    params={"appid": appid},
                )
                if online_resp.status_code == 200 and online_resp.content.strip():
                    players = online_resp.json().get("response", {}).get("player_count", "未知")
            except Exception as online_err:
                logger.warning(f"Steam 在线人数接口异常: {online_err}")

            result = {
                "name": data.get("name"),
                "appid": appid,
                "price": price_str,
                "discount_percent": discount,
                "review_summary": review_text,
                "current_players": players,
                "pc_min_requirements": _strip_html(pc_req.get("minimum", ""))[:300],
                "pc_rec_requirements": _strip_html(pc_req.get("recommended", ""))[:300],
                "source": "steam_live_api",
            }
            return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        logger.warning(f"Steam 实时接口异常，启用降级缓存: {e}")
        for fb_key, fb_data in FALLBACK_GAMES.items():
            if fb_key in game_name or fb_data.get("appid") == appid:
                return json.dumps(fb_data, ensure_ascii=False)
        return json.dumps({"error": f"Steam 接口暂不可达: {e}"}, ensure_ascii=False)
