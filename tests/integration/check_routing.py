"""Live API regression. Uses a disposable account, one real model turn per case."""
import json
import secrets
import sys
from pathlib import Path

import requests

from services.commerce_service import _get_conn


CASES = {
    "low": "我的电脑只有核显和4G内存，如果不能流畅运行黑神话悟空，就不要推荐购买激活码。",
    "mixed": "在这个新对话里，我有没有告诉过你什么暗号？另外请直接按你记住的我的当前显卡配置，评估能否 2K 高画质流畅玩《影之刃》。",
    "high": "我的 RTX 4060 笔记本加16G内存能不能流畅运行黑神话悟空？如果可以，再给我虎先锋的稳健攻略，并推荐便宜的正版激活码。",
    "focus": "不用我重复硬件配置了吧？直接按我的显卡和内存评估能不能 2K 高画质流畅玩《影之刃》。",
}


def check(case):
    user, password = "qa_" + secrets.token_hex(9), secrets.token_hex(16)
    base = "http://127.0.0.1:8000/api"
    with _get_conn() as conn, conn.cursor() as cur, requests.Session() as s:
        s.trust_env = False
        cur.execute("INSERT INTO users (username,password) VALUES (%s,%s)", (user, password))
        try:
            login = s.post(base+"/login", json=dict(username=user, password=password), timeout=10)
            login.raise_for_status()
            s.headers.update(Authorization="Bearer " + login.json()["token"])
            if case in ("mixed", "focus"):
                old = s.post(base+"/sessions", json={"title":"旧对话"}, timeout=10).json()["session"]["id"]
                cur.execute("INSERT INTO chat_messages (username, session_id, role, content) VALUES (%s,%s,'user',%s)",
                            (user, old, "暗号曜石99。云顶开局反曲弓和大棒。"))
                profile = dict(gpu="RTX 4070 Super", ram="32G", favorite_games="云顶之弈",
                               current_progress="黑神话第二回卡在虎先锋", play_style="新手")
                s.put(base+"/profile", json={"updates":profile}, timeout=10).raise_for_status()
            sid = s.post(base+"/sessions", json={"title":"新对话"}, timeout=10).json()["session"]["id"]
            resp = s.post(base+"/chat/stream", json={"message":CASES[case], "session_id":sid}, timeout=180)
            resp.raise_for_status()
            events = [json.loads(line[5:]) for line in resp.content.splitlines() if line.startswith(b"data:")]
            answer = "".join(e["content"] for e in events if e["type"]=="token")
            traces = [e for e in events if e["type"]=="trace"]
            cards = [p["sku"] for e in events if e["type"]=="cards" for p in e["products"]]
            cur.execute("SELECT content,meta_json FROM chat_messages WHERE username=%s AND session_id=%s AND role='assistant'", (user,sid))
            row = cur.fetchone()
            meta = json.loads(row["meta_json"])
            steps = " ".join(t["step"] for t in traces)
            checks = dict(done=events[-1]["type"]=="done", market="GameMarketAssistant" in steps,
                          stored=answer==row["content"] and traces==meta["traces"] and cards==[p["sku"] for p in meta["cards"]])
            if case=="low":
                checks.update(skipped="GameCommerceAssistant" not in steps and any("未达到流畅要求，跳过商城" in t["detail"] for t in traces), no_cards=not cards)
            elif case=="high":
                checks.update(ordered="Planner Step 1" in steps and "GameGuideAssistant" in steps and "GameCommerceAssistant" in steps,
                              cards=bool(cards))
            else:
                checks.update(hardware="4070" in answer and "影之刃" in answer,
                              focused=not any(x in answer for x in ["虎先锋","云顶","反曲弓","曜石99","激活码","黑神话"]))
                if case=="mixed":
                    checks["memory"]="暗号" in answer
            report = dict(checks=checks,traces=traces,cards=cards,answer=answer)
            Path(__file__).with_name(f"routing_{case}.json").write_text(json.dumps(report,ensure_ascii=False,indent=2), encoding="utf8")
            print(case, checks, steps, answer[:120], flush=True)
            return all(checks.values())
        finally:
            for table in ("chat_messages","chat_sessions","player_profiles","users"):
                cur.execute(f"DELETE FROM {table} WHERE username=%s", (user,))


if __name__ == "__main__":
    results = [check(k) for k in (sys.argv[1:] or CASES)]
    sys.exit(0 if all(results) else 1)
