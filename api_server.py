import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
import jwt
import pymysql
from fastapi import FastAPI, HTTPException, Header, UploadFile, File, Form, Query
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import Config
from core.chat_service import ChatService
from services.commerce_service import create_order, list_products, list_orders
from services.vision_service import analyze_game_screenshot

conf = Config()
app = FastAPI(title="GamePilot API Server", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
DIST_DIR = BASE_DIR / "static" / "dist"
LEGACY_INDEX = BASE_DIR / "static" / "index.html"

(DIST_DIR / "assets").mkdir(parents=True, exist_ok=True)
app.mount("/assets", StaticFiles(directory=DIST_DIR / "assets"), name="assets")

# 会话缓存（按用户隔离 ChatService）
_user_sessions: dict[str, ChatService] = {}


def get_chat_service(username: str) -> ChatService:
    if username not in _user_sessions:
        _user_sessions[username] = ChatService(username)
    return _user_sessions[username]


def verify_jwt(authorization: str = Header(None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="登录凭证缺失，请重新登录")
    token = authorization.split(" ", 1)[1]
    try:
        payload = jwt.decode(token, conf.jwt_secret, algorithms=[conf.jwt_algorithm])
        return payload["username"]
    except Exception:
        raise HTTPException(status_code=401, detail="登录状态已过期，请重新登录")


class LoginReq(BaseModel):
    username: str
    password: str


class ChatReq(BaseModel):
    message: str
    session_id: str | None = None


class OrderReq(BaseModel):
    product_id: int


class ProfileUpdateReq(BaseModel):
    updates: dict[str, str]


class SessionCreateReq(BaseModel):
    title: str = "新对话"


class SessionRenameReq(BaseModel):
    title: str


@app.get("/")
async def index():
    dist_index = DIST_DIR / "index.html"
    if dist_index.exists():
        return FileResponse(dist_index)
    return FileResponse(LEGACY_INDEX)


@app.get("/favicon.svg")
async def favicon():
    fav = DIST_DIR / "favicon.svg"
    if fav.exists():
        return FileResponse(fav, media_type="image/svg+xml")
    raise HTTPException(status_code=404, detail="Not found")


@app.post("/api/login")
async def login(req: LoginReq):
    conn = pymysql.connect(
        host=conf.mysql_host,
        port=conf.mysql_port,
        user=conf.mysql_user,
        password=conf.mysql_password,
        database=conf.mysql_database,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, password FROM users WHERE username = %s",
                (req.username.strip(),),
            )
            user = cur.fetchone()
    finally:
        conn.close()

    if not user or user["password"] != req.password:
        raise HTTPException(status_code=401, detail="用户名或密码不正确（演示账号：gamer / 123456）")

    exp = datetime.now(timezone.utc) + timedelta(days=conf.jwt_expiration_days)
    token = jwt.encode(
        {"username": user["username"], "exp": exp},
        conf.jwt_secret,
        algorithm=conf.jwt_algorithm,
    )
    return {"token": token, "username": user["username"]}


# ---------------- 玩家画像管理（跨会话全局共享） ----------------

@app.get("/api/profile")
async def get_profile(authorization: str = Header(None)):
    username = verify_jwt(authorization)
    svc = get_chat_service(username)
    return {"username": username, "profile": svc.memory.get_profile()}


@app.put("/api/profile")
async def update_profile(req: ProfileUpdateReq, authorization: str = Header(None)):
    username = verify_jwt(authorization)
    svc = get_chat_service(username)
    svc.memory.update_profile(req.updates)
    return {"username": username, "profile": svc.memory.get_profile()}


@app.delete("/api/profile/{key}")
async def delete_profile_item(key: str, authorization: str = Header(None)):
    username = verify_jwt(authorization)
    svc = get_chat_service(username)
    profile = svc.memory.delete_profile_key(key)
    return {"username": username, "profile": profile}


# ---------------- 多会话历史管理 ----------------

@app.get("/api/sessions")
async def get_sessions(authorization: str = Header(None)):
    username = verify_jwt(authorization)
    svc = get_chat_service(username)
    return {"sessions": svc.memory.list_sessions()}


@app.post("/api/sessions")
async def create_new_session(
    req: SessionCreateReq | None = None,
    authorization: str = Header(None),
):
    username = verify_jwt(authorization)
    svc = get_chat_service(username)
    title = req.title if req else "新对话"
    session = svc.memory.create_session(title)
    return {"session": session}


@app.patch("/api/sessions/{session_id}")
async def rename_existing_session(
    session_id: str,
    req: SessionRenameReq,
    authorization: str = Header(None),
):
    username = verify_jwt(authorization)
    svc = get_chat_service(username)
    try:
        updated = svc.memory.rename_session(session_id, req.title)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not updated:
        raise HTTPException(status_code=404, detail="目标会话不存在")
    return {"session": updated}


@app.delete("/api/sessions/{session_id}")
async def remove_session(session_id: str, authorization: str = Header(None)):
    username = verify_jwt(authorization)
    svc = get_chat_service(username)
    ok = svc.memory.delete_session(session_id)
    if not ok:
        raise HTTPException(status_code=404, detail="目标会话不存在")
    return {"success": True, "session_id": session_id}


@app.get("/api/sessions/{session_id}/messages")
async def get_session_history(
    session_id: str,
    limit: int = Query(100, ge=1, le=300),
    authorization: str = Header(None),
):
    username = verify_jwt(authorization)
    svc = get_chat_service(username)
    session = svc.memory.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="目标会话不存在")
    messages = svc.memory.get_session_messages(session_id, limit=limit)
    return {"session": session, "messages": messages}


@app.get("/api/history")
async def get_history_compat(
    session_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    authorization: str = Header(None),
):
    username = verify_jwt(authorization)
    svc = get_chat_service(username)
    target = svc.memory.ensure_session(session_id)
    messages = svc.memory.get_session_messages(target["id"], limit=limit)
    return {"session": target, "messages": messages}


@app.delete("/api/memory")
async def clear_memory(
    scope: str = Query("chat", pattern="^(chat|all)$"),
    session_id: str | None = Query(None),
    authorization: str = Header(None),
):
    username = verify_jwt(authorization)
    svc = get_chat_service(username)
    if scope == "all":
        svc.memory.clear()
        return {"success": True, "scope": "all"}
    if session_id:
        svc.memory.clear_session_messages(session_id)
    else:
        svc.memory.clear_all_messages()
    return {"success": True, "scope": "chat", "session_id": session_id}


# ---------------- 对话流（纯文本 & 多模态截图识图） ----------------

@app.post("/api/chat/stream")
async def chat_stream(req: ChatReq, authorization: str = Header(None)):
    username = verify_jwt(authorization)
    if not req.message or not req.message.strip():
        raise HTTPException(status_code=400, detail="提问内容不能为空")
    svc = get_chat_service(username)
    active_session = svc.memory.ensure_session(req.session_id)
    sid = active_session["id"]

    def event_generator():
        for ev in svc.chat_stream(req.message.strip(), session_id=sid):
            yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post("/api/chat/vision-stream")
async def chat_vision_stream(
    message: str = Form(""),
    session_id: str = Form(""),
    image: UploadFile = File(...),
    authorization: str = Header(None),
):
    """接收游戏截图 + 文本提问：先多模态视觉解析，再无缝进入 A2A 协作流式链路。"""
    username = verify_jwt(authorization)
    mime_type = (image.content_type or "image/png").lower()
    if not mime_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="仅支持上传 PNG、JPG 或 WebP 格式图片")

    image_bytes = await image.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="上传的图片内容为空")
    if len(image_bytes) > 8 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="图片大小超过 8 MB 上限，请压缩后重新上传")

    svc = get_chat_service(username)
    active_session = svc.memory.ensure_session(session_id.strip() or None)
    sid = active_session["id"]
    clean_msg = message.strip()
    display_msg = clean_msg or "请结合这张游戏截图分析局面并给出攻略建议"
    user_meta = {
        "has_image": True,
        "image_name": image.filename or "screenshot.png",
    }

    def event_generator():
        t0 = time.perf_counter()
        try:
            vision_summary = analyze_game_screenshot(image_bytes, mime_type, clean_msg)
            elapsed = round(time.perf_counter() - t0, 2)
            vl_trace = {
                "type": "trace",
                "step": "多模态视觉解析 (VL)",
                "detail": vision_summary[:110] + ("…" if len(vision_summary) > 110 else ""),
                "elapsed": elapsed,
            }
            yield f"data: {json.dumps(vl_trace, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'token', 'content': f'截图视觉解析失败：{e}'}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"
            return

        enriched_query = (
            f"{display_msg}\n\n"
            f"【游戏截图视觉识别结果】：\n{vision_summary}"
        )
        user_meta["vision_summary"] = vision_summary[:260]
        for ev in svc.chat_stream(
            enriched_query,
            session_id=sid,
            display_user_input=display_msg,
            user_meta=user_meta,
            pre_traces=[vl_trace],
        ):
            yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


# ---------------- 自营商城与模拟订单 ----------------

@app.get("/api/products")
async def get_store_products(
    category: str = Query(""),
    game_name: str = Query(""),
    keyword: str = Query(""),
    authorization: str = Header(None),
):
    verify_jwt(authorization)
    items = list_products(
        game_name=game_name.strip(),
        category=category.strip(),
        keyword=keyword.strip(),
        only_in_stock=False,
        limit=50,
    )
    return {"count": len(items), "products": items}


@app.get("/api/orders")
async def get_my_orders(authorization: str = Header(None)):
    username = verify_jwt(authorization)
    items = list_orders(username, limit=50)
    return {"count": len(items), "orders": items}


@app.post("/api/orders")
async def place_order(req: OrderReq, authorization: str = Header(None)):
    username = verify_jwt(authorization)
    try:
        order = create_order(username, req.product_id)
        return {"success": True, "order": order}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    print("🚀 启动 GamePilot Web 服务: http://127.0.0.1:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
