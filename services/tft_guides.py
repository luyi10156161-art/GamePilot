"""云顶时效查询只展示能追溯到具体赛季或补丁的近期搜索摘要。"""
import json
import re
from datetime import date
from urllib.parse import urlsplit

from create_logger import get_logger
from services.search_service import web_search_game_guides

logger = get_logger("TFTGuides")
GAME = re.compile(r"云顶(?:之[弈奕])?|(?<![a-z])TFT(?![a-z])|Teamfight Tactics", re.I)
SOURCE_GAME = re.compile(r"云顶之[弈奕]|云顶\s*S\d|(?<![a-z])TFT(?![a-z])|Teamfight Tactics", re.I)
MAX_AGE_DAYS = 30
PATCH = re.compile(r"(?<![\d.S])(\d{1,2}\.\d{1,2}[a-z]?)\s*(?=版本|补丁)|(?:版本|补丁|patch)\s*(\d{1,2}\.\d{1,2}[a-z]?)(?![\d.])", re.I)
SEASON = re.compile(r"(?<![a-z])S\d{1,2}(?:\.5)?(?!\d)", re.I)


def versions(text: str) -> tuple[str, str]:
    seasons = {s.upper() for s in SEASON.findall(text)}
    patches = {(a or b).lower() for a, b in PATCH.findall(text)}
    # 多个补丁可能是新旧版对比，不能自动选其中一个。
    return (next(iter(seasons)) if len(seasons) == 1 else "",
            next(iter(patches)) if len(patches) == 1 else "")


def requested_version(text: str) -> str:
    season, patch = versions(text)
    # 单独传入的 MCP 版本参数可以省略“版本”前后缀。
    if re.fullmatch(r"\d{1,2}\.\d{1,2}[a-z]?", text, re.I):
        return text.lower()
    return patch or season


LINEUP = re.compile(
    r"(?:阵容组成|阵容构成|阵容搭配|阵容成员|主C)\s*[为是：:]\s*\S{2,}"
    r"|[\u4e00-\u9fff]{2,}、[\u4e00-\u9fff]{2,}双C"
    r"|(?:\d{2}|主C|羁绊|阵容).{0,25}(?:搭配|配合|配)[\u4e00-\u9fff]{2,}"
    r"|[\u4e00-\u9fff]{2,}[+＋][\u4e00-\u9fff]{2,}[+＋][\u4e00-\u9fff]{2,}",
    re.I,
)


def wants_recent_comps(text: str) -> bool:
    question = re.split(r"（玩家画像参考：|\n【玩家画像】", text)[0]
    return bool(GAME.search(question)
                and re.search(r"阵容|上分|强势体系|comp[s]?", question, re.I)
                and re.search(r"最新|最近|当前|现在|近期|本版|新版本|这版本|新赛季|本赛季|今天|当下|时下|目前|latest|current", question, re.I)
                and not re.search(r"美测服|测试服|PBE|怀旧服", question, re.I))


def _candidate(page: dict, today: date) -> dict | None:
    title = (page.get("title") or "").strip()
    snippet = (page.get("snippet") or "").strip()
    url = (page.get("url") or "").strip()
    try:
        link = urlsplit(url)
        published = date.fromisoformat(str(page.get("published"))[:10])
    except ValueError:
        return None
    if link.scheme not in ("http", "https") or not link.hostname:
        return None
    if not 0 <= (today - published).days <= MAX_AGE_DAYS:
        return None
    if not SOURCE_GAME.search(title) or not re.search(r"阵容|上分|comps?", title, re.I):
        return None
    if re.search(r"金铲铲|美测服|测试服|PBE|怀旧|回顾|复刻|转会|首发名单", title, re.I):
        return None
    if any(int(year) != published.year for year in re.findall(r"(?<!\d)(20\d{2})(?!\d)", title)):
        return None
    season, patch = versions(title + " " + snippet[:180])
    if patch and season and season != "S" + patch.split(".")[0]:
        return None
    if not (season or patch):
        return None
    # 只取带具体配队信息的原句，避免把标题、泛泛的运营技巧当作阵容。
    quotes = []
    for sentence in re.split(r"[。！？\n]", snippet):
        sentence = sentence.strip()
        if not 6 <= len(sentence) <= 155 or re.search(r"金铲铲|铲子|胜率|吃鸡率|%", sentence):
            continue
        if LINEUP.search(sentence):
            quotes.append(sentence)
        if len(quotes) == 2:
            break
    if not quotes:
        return None
    return dict(title=title, url=url, published=published.isoformat(),
                version=patch or season, season=season, patch=patch, quotes=quotes)


def search_comps(today: date, version: str = "") -> tuple[list[dict], str]:
    """按发布时间排序，第一轮无有效结果时才换短关键词。"""
    queries = ['"云顶之弈" "阵容"', '云顶之弈阵容推荐']
    available = False
    hits = {}
    titles = set()
    for term in queries:
        query = f"{term} {version}".strip()
        data = json.loads(web_search_game_guides(query, max_results=10))
        if data["provider"] == "none":
            if not available:
                return [], data["message"]
            break
        available = True
        for page in data["results"]:
            item = _candidate(page, today)
            if not item or (version and version not in (item["season"], item["patch"])):
                continue
            if item["title"] not in titles and item["url"] not in hits:
                hits[item["url"]] = item
                titles.add(item["title"])
        logger.info("云顶检索 %s | %s | 候选 %d 条，保留 %d 条",
                    today, query, len(data["results"]), len(hits))
        if hits:
            break

    return list(hits.values()), ""


def recent_comps(today: date, requested_version: str = "") -> str:
    hits, error = search_comps(today, requested_version)
    return format_comps(today, hits, error)


def format_comps(today: date, hits: list[dict], error: str = "") -> str:
    if error and not hits:
        return f"截至 {today}，{error}无法核实《云顶之弈》最新阵容。"
    if not hits:
        return (f"截至 {today}，近 {MAX_AGE_DAYS} 天内没有检索到同时具备发布日期、"
                "赛季或补丁标识和具体阵容信息的匹配攻略，无法核实《云顶之弈》最新阵容。")

    lines = [f"截至 {today}，查到了《云顶之弈》近期阵容攻略，"
             "但未核实当前补丁的强度排名。以下是搜索摘要原文，仅供对应版本参考。"]
    for item in sorted(hits, key=lambda x: x["published"], reverse=True)[:3]:
        lines.append(f"\n{item['published']} · {item['version']} · {item['title']}")
        lines.extend(f"「{quote}」" for quote in item["quotes"])
        lines.append(f"来源：{item['url']}")
    return "\n".join(lines)
