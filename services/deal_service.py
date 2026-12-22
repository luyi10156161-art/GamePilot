import json
import httpx
from create_logger import  get_logger

logger = get_logger("DealService")

CN_TO_EN = {
    "黑神话：悟空": "Black Myth: Wukong",
    "黑神话悟空": "Black Myth: Wukong",
    "黑神话": "Black Myth: Wukong",
    "艾尔登法环": "Elden Ring",
    "赛博朋克2077": "Cyberpunk 2077",
    "只狼": "Sekiro",
    "博德之门3": "Baldur's Gate 3",
}

def get_game_deals(game_name: str) -> str:
    """通过 CheapShark API 查询跨平台历史最低价与当前折扣（美元参考）。"""
    query = game_name.strip()
    for cn, en in CN_TO_EN.items():
        if cn in query:
            query = en
            break

    try:
        # 使用 Client 复用底层连接，并携带明确 User-Agent（CheapShark 拒绝默认 python-httpx 头返回 400）
        with httpx.Client(
            timeout=8.0,
            headers={"User-Agent": "GamePilot/2.0 (gamepilot-integration)"},
        ) as client:
            # --- 第一步：按游戏名搜索，获取 CheapShark 内部的 gameID ---
            resp = client.get(
                "https://www.cheapshark.com/api/1.0/games",
                params={"title": query, "limit": 3},  # 最多返回前 3 个最匹配的结果
            )
            resp.raise_for_status()
            games = resp.json()

            if not games:
                return json.dumps({"game": game_name, "message": "CheapShark 暂未收录该游戏的跨平台史低数据"},ensure_ascii=False)

            top = games[0]
            game_id = top["gameID"]

            # --- 第二步：用 gameID 查询该游戏的史低价及各平台当前折扣明细 ---
            detail = client.get(
                "https://www.cheapshark.com/api/1.0/games",
                params={"id": game_id},
            ).json()

            cheapest_ever = detail.get("cheapestPriceEver",{})
            deals = detail.get("deals",[])[:3]

            result = {
                "title": detail.get("info", {}).get("title", query),  # 游戏官方英文标题
                "current_cheapest_usd": f"${top.get('cheapest', 'N/A')}",  # 全网当前最低价（美元）
                "historical_low_usd": f"${cheapest_ever.get('price', 'N/A')}",  # 历史最低价（美元）
                # 列表推导式：整理前 3 个平台的具体折扣信息
                "top_deals": [
                    {
                        "store_id": d.get("storeID"),  # 商店编号（如 "1" 代表 Steam）
                        "price_usd": f"${d.get('price')}",  # 当前折后价
                        "retail_price_usd": f"${d.get('retailPrice')}",  # 原价
                        # 接口返回的 savings 是带小数的字符串（如 "50.0123"），先转 float 再四舍五入取整拼上 %
                        "savings_percent": f"{round(float(d.get('savings', 0)))}%",
                    }
                    for d in deals
                ],
                "source": "cheapshark_live_api",  # 标记数据来源为 CheapShark 实时接口
            }
            return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        logger.warning(f"CheapShark 查询失败: {e}")
        return json.dumps({"game": game_name, "error": f"跨平台比价接口暂不可达: {e}"}, ensure_ascii=False)
