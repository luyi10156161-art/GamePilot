"""云顶正式服攻略按需刷新；python -m services.guide_updates 可立即刷新。"""
import hashlib
import json
import re
import time
from argparse import ArgumentParser
from datetime import date, datetime, timedelta, timezone
from threading import Lock
from urllib.parse import urljoin

import httpx

from create_logger import get_logger
from services.es_rag_service import ESHybridRAGService, GUIDE_FIELDS
from services.tft_guides import MAX_AGE_DAYS, format_comps, requested_version, search_comps

logger = get_logger("GuideUpdates")
RIOT = "https://teamfighttactics.leagueoflegends.com/en-us/news/tags/patch-notes/"
REFRESH_HOURS = 6
_refresh = Lock()


def parse_patch(html: str, today: date) -> dict | None:
    """只认 Riot TFT 补丁列表卡片里的版本链接与对应发布日期。"""
    notes = []
    for anchor in re.findall(r"<a\b[^>]*>.*?</a>", html, re.I | re.S):
        path = re.search(r'href="(/en-us/news/game-updates/teamfight-tactics-patch-(\d+)-(\d+[a-z]?)(?:-notes)?/?)"', anchor)
        stamp = re.search(r'<time\b[^>]*datetime="(\d{4}-\d{2}-\d{2})', anchor, re.I)
        if not path or not stamp:
            continue
        try:
            published = date.fromisoformat(stamp[1])
        except ValueError:
            continue
        if 0 <= (today - published).days <= MAX_AGE_DAYS:
            notes.append(dict(patch=f"{path[2]}.{path[3]}", published=stamp[1],
                              url=urljoin(RIOT, path[1])))
    return max(notes, key=lambda n: n["published"], default=None)


def official_patch(today: date) -> dict | None:
    try:
        response = httpx.get(RIOT, timeout=8)
        response.raise_for_status()
        return parse_patch(response.text, today)
    except httpx.HTTPError as exc:
        logger.warning("Riot 公告读取失败 %s", type(exc).__name__)
        return None


def matches(item: dict, note: dict) -> bool:
    # 公告只确认补丁号，不能证明国服已上线或强度排行。
    return (item["patch"] == note["patch"] and item["published"] >= note["published"]
            and (not item["season"] or item["season"] == "S" + note["patch"].split(".")[0]))


def store_guide(rag, item: dict, checked_patch: str, now: datetime) -> str:
    identity = [item[key] for key in ("url", "season", "patch")]
    doc_id = "web_" + hashlib.sha256(json.dumps(identity).encode()).hexdigest()
    digest = hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest()
    index = rag.index
    old = rag.es.options(ignore_status=404).get(
        index=index, id=doc_id, source_includes=["content_hash"])
    stamp = dict(updated_at=now.isoformat(), checked_patch=checked_patch)
    if old.get("found") and old["_source"].get("content_hash") == digest:
        if checked_patch == "explicit":
            return "已存在"
        rag.es.update(index=index, id=doc_id, doc=stamp)
        return "复用向量"
    text = "\n".join(item["quotes"])
    doc = dict(doc_id=doc_id, game_name="云顶之弈", category="tft_web", title=item["title"],
               version=item["version"], season=item["season"], patch=item["patch"],
               published=item["published"], source_url=item["url"], content=text,
               content_hash=digest, **stamp)
    doc["content_vector"] = rag._embed_query(f"云顶之弈 {item['title']}\n{text}")
    rag.es.index(index=index, id=doc_id, document=doc)
    return "更新" if old.get("found") else "新增"


def cached_guides(rag, now: datetime, today: date, checked_patch: str) -> list[dict]:
    filters = [
        {"term": {"category": "tft_web"}}, {"term": {"checked_patch": checked_patch}},
        {"range": {"updated_at": {"gte": (now - timedelta(hours=REFRESH_HOURS)).isoformat(),
                                  "lte": now.isoformat()}}},
        {"range": {"published": {"gte": (today - timedelta(days=MAX_AGE_DAYS)).isoformat(),
                                 "lte": today.isoformat()}}},
    ]
    response = rag.es.search(index=rag.index, query={"bool": {"filter": filters}},
                             size=20, sort=[{"published": "desc"}], source_excludes=["content_vector"])
    pages = [hit["_source"] for hit in response["hits"]["hits"]]
    return [dict(title=p["title"], url=p["source_url"], published=p["published"],
                 season=p["season"], patch=p["patch"], version=p["version"],
                 quotes=p["content"].splitlines()) for p in pages]


def refresh(rag, today: date, note: dict | None, version: str, force: bool):
    now = datetime.now(timezone.utc)
    key = note["patch"] if note else "unknown"
    # 指定版本的查询不占用普通查询的缓存。
    if not force and not version:
        try:
            cached = cached_guides(rag, now, today, key)
            if cached:
                logger.info("ES 缓存命中 %d 条，公告 %s", len(cached), key)
                return cached, ""
        except Exception as exc:
            logger.warning("ES 缓存不可用 %s，继续联网", type(exc).__name__)

    items, error = search_comps(today, version or (note["patch"] if note else ""))
    if note and not version and not error and not any(matches(i, note) for i in items):
        # 找不到精确补丁时，单独保留近期赛季资料，绝不补写补丁号。
        items, error = search_comps(today)
    if items:
        try:
            rag.es.indices.put_mapping(index=rag.index, properties=GUIDE_FIELDS)
            for item in items:
                action = store_guide(rag, item, key if not version else "explicit", now)
                logger.info("ES %s %s %s", action, item["version"], item["url"])
            rag.es.indices.refresh(index=rag.index)
        except Exception as exc:
            logger.warning("攻略未完全入库 %s，返回本次联网结果", type(exc).__name__)
    return items, error


def updated_comps(today: date, version: str = "", force: bool = False) -> str:
    requested = requested_version(version)
    if version and not requested:
        return "无法识别指定的赛季或补丁号。"
    note = official_patch(today)
    with _refresh:
        rag = ESHybridRAGService()
        try:
            items, error = refresh(rag, today, note, requested, force)
        finally:
            rag.es.close()
            rag.emb_client.close()
    header = "暂时无法确认 Riot 最新补丁公告，以下资料未完成补丁核验。"
    if note:
        header = (f"Riot 国际服补丁公告 {note['patch']}（{note['published']}，以公告日期为准）\n"
                  f"{note['url']}\n不代表国服已同步。")
        confirmed = [i for i in items if matches(i, note)]
        if confirmed:
            items = confirmed
            header += "\n以下摘要的补丁号与公告一致，未核实强度排名。"
        elif items:
            header += "\n没有与该补丁明确匹配的资料，以下仅为其他版本或赛季参考。"
    return header + "\n\n" + format_comps(today, items, error)


if __name__ == "__main__":
    parser = ArgumentParser(description="增量更新云顶攻略")
    parser.add_argument("--watch", action="store_true", help="持续运行，每六小时刷新一次")
    args = parser.parse_args()
    while True:
        print(updated_comps(date.today(), force=True))
        if not args.watch:
            break
        time.sleep(REFRESH_HOURS * 3600)
