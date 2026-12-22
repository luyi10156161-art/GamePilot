import json
import uuid
import pymysql
from langchain_openai import ChatOpenAI
from config import Config
from create_logger import get_logger
from core.main_prompts import PROFILE_EXTRACT_PROMPT

logger = get_logger("PlayerMemory")

_SCHEMA_READY = False


class PlayerMemory:
    """管理单个用户的多会话对话历史与跨会话长期玩家画像（MySQL 持久化）。"""

    def __init__(self, username: str):
        self.username = username
        self.conf = Config()
        self.fast_llm = ChatOpenAI(
            model=self.conf.fast_model,
            api_key=self.conf.llm_api_key,
            base_url=self.conf.llm_base_url,
            temperature=0.0,
            # 关闭思考模式，将意图识别/画像抽取延迟压到 0.5s 以内
            extra_body={"enable_thinking": False},
        )
        self._ensure_schema()

    def _conn(self):
        return pymysql.connect(
            host=self.conf.mysql_host,
            port=self.conf.mysql_port,
            user=self.conf.mysql_user,
            password=self.conf.mysql_password,
            database=self.conf.mysql_database,
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True,
        )

    def _ensure_schema(self):
        """幂等建表与旧表字段平滑升级，无需手动清库即可支持多会话与元数据恢复。"""
        global _SCHEMA_READY
        if _SCHEMA_READY:
            return
        try:
            conn = self._conn()
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        CREATE TABLE IF NOT EXISTS chat_sessions (
                            id VARCHAR(36) PRIMARY KEY,
                            username VARCHAR(50) NOT NULL,
                            title VARCHAR(120) NOT NULL DEFAULT '新对话',
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                            INDEX idx_sess_user_updated (username, updated_at)
                        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                        """
                    )
                    cur.execute(
                        """
                        SELECT COLUMN_NAME
                        FROM INFORMATION_SCHEMA.COLUMNS
                        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'chat_messages'
                        """,
                        (self.conf.mysql_database,),
                    )
                    existing_cols = {r["COLUMN_NAME"] for r in cur.fetchall()}
                    if "session_id" not in existing_cols:
                        cur.execute(
                            "ALTER TABLE chat_messages ADD COLUMN session_id VARCHAR(36) DEFAULT NULL AFTER username"
                        )
                        cur.execute(
                            "ALTER TABLE chat_messages ADD INDEX idx_user_session (username, session_id, id)"
                        )
                    if "meta_json" not in existing_cols:
                        cur.execute(
                            "ALTER TABLE chat_messages ADD COLUMN meta_json MEDIUMTEXT DEFAULT NULL AFTER content"
                        )
                _SCHEMA_READY = True
            finally:
                conn.close()
        except Exception as e:
            logger.warning(f"多会话表结构自检跳过（数据库暂未连接或权限受限）: {e}")

    @staticmethod
    def _summarize_title(text: str) -> str:
        clean = " ".join((text or "").strip().split())
        if not clean:
            return "新对话"
        return clean[:26] + ("…" if len(clean) > 26 else "")

    @staticmethod
    def _serialize_dt(val) -> str:
        if val is None:
            return ""
        return val.strftime("%Y-%m-%d %H:%M:%S") if hasattr(val, "strftime") else str(val)

    def _migrate_legacy_messages(self, cur):
        """将旧版无 session_id 的历史消息自动归入一个默认历史会话，防止旧记录丢失。"""
        cur.execute(
            "SELECT id, role, content FROM chat_messages WHERE username = %s AND session_id IS NULL ORDER BY id ASC",
            (self.username,),
        )
        legacy_rows = cur.fetchall()
        if not legacy_rows:
            return
        first_user = next((r["content"] for r in legacy_rows if r["role"] == "user"), "")
        title = self._summarize_title(first_user) if first_user else "历史对话记录"
        legacy_sid = uuid.uuid4().hex
        cur.execute(
            "INSERT INTO chat_sessions (id, username, title) VALUES (%s, %s, %s)",
            (legacy_sid, self.username, title),
        )
        cur.execute(
            "UPDATE chat_messages SET session_id = %s WHERE username = %s AND session_id IS NULL",
            (legacy_sid, self.username),
        )
        logger.info(f"[{self.username}] 已自动迁移 {len(legacy_rows)} 条旧版消息至会话 {legacy_sid}")

    def list_sessions(self) -> list[dict]:
        """获取当前用户的全部会话列表（按最近更新时间倒序）。"""
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                self._migrate_legacy_messages(cur)
                cur.execute(
                    """
                    SELECT
                        s.id,
                        s.title,
                        s.created_at,
                        s.updated_at,
                        COUNT(m.id) AS message_count
                    FROM chat_sessions s
                    LEFT JOIN chat_messages m
                        ON m.username = s.username AND m.session_id = s.id
                    WHERE s.username = %s
                    GROUP BY s.id, s.title, s.created_at, s.updated_at
                    ORDER BY s.updated_at DESC, s.created_at DESC
                    """,
                    (self.username,),
                )
                rows = cur.fetchall()
                return [
                    {
                        "id": r["id"],
                        "title": r["title"],
                        "message_count": int(r["message_count"] or 0),
                        "created_at": self._serialize_dt(r["created_at"]),
                        "updated_at": self._serialize_dt(r["updated_at"]),
                    }
                    for r in rows
                ]
        finally:
            conn.close()

    def create_session(self, title: str = "新对话") -> dict:
        """创建新对话会话。"""
        sid = uuid.uuid4().hex
        clean_title = (title or "新对话").strip()[:120] or "新对话"
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO chat_sessions (id, username, title) VALUES (%s, %s, %s)",
                    (sid, self.username, clean_title),
                )
                cur.execute(
                    "SELECT id, title, created_at, updated_at FROM chat_sessions WHERE id = %s",
                    (sid,),
                )
                row = cur.fetchone()
                return {
                    "id": row["id"],
                    "title": row["title"],
                    "message_count": 0,
                    "created_at": self._serialize_dt(row["created_at"]),
                    "updated_at": self._serialize_dt(row["updated_at"]),
                }
        finally:
            conn.close()

    def get_session(self, session_id: str) -> dict | None:
        if not session_id:
            return None
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        s.id, s.title, s.created_at, s.updated_at,
                        COUNT(m.id) AS message_count
                    FROM chat_sessions s
                    LEFT JOIN chat_messages m
                        ON m.username = s.username AND m.session_id = s.id
                    WHERE s.username = %s AND s.id = %s
                    GROUP BY s.id, s.title, s.created_at, s.updated_at
                    """,
                    (self.username, session_id),
                )
                row = cur.fetchone()
                if not row:
                    return None
                return {
                    "id": row["id"],
                    "title": row["title"],
                    "message_count": int(row["message_count"] or 0),
                    "created_at": self._serialize_dt(row["created_at"]),
                    "updated_at": self._serialize_dt(row["updated_at"]),
                }
        finally:
            conn.close()

    def ensure_session(self, session_id: str | None = None) -> dict:
        """确保返回当前用户有效会话：指定会话存在则返回，否则取最近会话或新建。"""
        if session_id:
            existing = self.get_session(session_id)
            if existing:
                return existing
        sessions = self.list_sessions()
        if sessions:
            return sessions[0]
        return self.create_session("新对话")

    def rename_session(self, session_id: str, title: str) -> dict | None:
        clean_title = (title or "").strip()[:120]
        if not clean_title:
            raise ValueError("会话标题不能为空")
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE chat_sessions SET title = %s WHERE id = %s AND username = %s",
                    (clean_title, session_id, self.username),
                )
                if cur.rowcount == 0 and not self.get_session(session_id):
                    return None
            return self.get_session(session_id)
        finally:
            conn.close()

    def delete_session(self, session_id: str) -> bool:
        """删除单个会话及其消息（不影响跨会话玩家画像）。"""
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM chat_messages WHERE username = %s AND session_id = %s",
                    (self.username, session_id),
                )
                cur.execute(
                    "DELETE FROM chat_sessions WHERE username = %s AND id = %s",
                    (self.username, session_id),
                )
                return cur.rowcount > 0
        finally:
            conn.close()

    def add_message(
        self,
        role: str,
        content: str,
        session_id: str | None = None,
        meta: dict | None = None,
    ) -> dict | None:
        """写入对话消息；若为新会话首条用户提问，自动生成会话标题并返回更新后的会话信息。"""
        meta_str = json.dumps(meta, ensure_ascii=False) if meta else None
        updated_session = None
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO chat_messages (username, session_id, role, content, meta_json) VALUES (%s, %s, %s, %s, %s)",
                    (self.username, session_id, role, content, meta_str),
                )
                if session_id:
                    if role == "user":
                        cur.execute(
                            "SELECT title FROM chat_sessions WHERE id = %s AND username = %s",
                            (session_id, self.username),
                        )
                        srow = cur.fetchone()
                        if srow and srow["title"] in ("新对话", ""):
                            auto_title = self._summarize_title(content)
                            cur.execute(
                                "UPDATE chat_sessions SET title = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s AND username = %s",
                                (auto_title, session_id, self.username),
                            )
                        else:
                            cur.execute(
                                "UPDATE chat_sessions SET updated_at = CURRENT_TIMESTAMP WHERE id = %s AND username = %s",
                                (session_id, self.username),
                            )
                    else:
                        cur.execute(
                            "UPDATE chat_sessions SET updated_at = CURRENT_TIMESTAMP WHERE id = %s AND username = %s",
                            (session_id, self.username),
                        )
            if session_id:
                updated_session = self.get_session(session_id)
            return updated_session
        finally:
            conn.close()

    def get_session_messages(self, session_id: str, limit: int = 100) -> list[dict]:
        """按时间正序获取指定会话的消息及结构化元数据（轨迹、商品卡片、截图摘要等）。"""
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, session_id, role, content, meta_json, created_at
                    FROM chat_messages
                    WHERE username = %s AND session_id = %s
                    ORDER BY id DESC
                    LIMIT %s
                    """,
                    (self.username, session_id, limit),
                )
                rows = list(reversed(cur.fetchall()))
                result = []
                for r in rows:
                    meta = None
                    if r.get("meta_json"):
                        try:
                            meta = json.loads(r["meta_json"])
                        except Exception:
                            meta = None
                    result.append(
                        {
                            "id": r["id"],
                            "session_id": r["session_id"],
                            "role": r["role"],
                            "content": r["content"],
                            "meta": meta,
                            "created_at": self._serialize_dt(r["created_at"]),
                        }
                    )
                return result
        finally:
            conn.close()

    def get_recent_messages(self, limit: int = 10, session_id: str | None = None) -> list[dict]:
        """获取最近 limit 条消息供大模型上下文拼接（传入 session_id 时严格按会话隔离短期上下文）。"""
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                if session_id:
                    cur.execute(
                        "SELECT role, content FROM chat_messages WHERE username = %s AND session_id = %s ORDER BY id DESC LIMIT %s",
                        (self.username, session_id, limit),
                    )
                else:
                    cur.execute(
                        "SELECT role, content FROM chat_messages WHERE username = %s ORDER BY id DESC LIMIT %s",
                        (self.username, limit),
                    )
                rows = cur.fetchall()
            return list(reversed(rows))
        finally:
            conn.close()

    def get_profile(self) -> dict[str, str]:
        """获取玩家长期画像（跨会话全局共享）。"""
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT memory_key, memory_value FROM player_profiles WHERE username = %s ORDER BY id ASC",
                    (self.username,),
                )
                return {r["memory_key"]: r["memory_value"] for r in cur.fetchall()}
        finally:
            conn.close()

    def update_profile(self, updates: dict[str, str]):
        """新增或更新玩家画像字段。"""
        if not updates:
            return
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                for key, value in updates.items():
                    k = str(key).strip()[:64]
                    v = str(value).strip()[:500]
                    if k and v:
                        cur.execute(
                            """
                            INSERT INTO player_profiles (username, memory_key, memory_value)
                            VALUES (%s, %s, %s)
                            ON DUPLICATE KEY UPDATE memory_value = VALUES(memory_value)
                            """,
                            (self.username, k, v),
                        )
        finally:
            conn.close()

    def delete_profile_key(self, key: str) -> dict[str, str]:
        """删除单条玩家画像属性并返回最新画像。"""
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM player_profiles WHERE username = %s AND memory_key = %s",
                    (self.username, key),
                )
        finally:
            conn.close()
        return self.get_profile()

    def extract_and_save_profile(self, user_text: str) -> dict[str, str]:
        """用快速模型从用户话语中自动抽取显卡、操作水平、进度等长期画像。"""
        try:
            resp = self.fast_llm.invoke([
                ("system", PROFILE_EXTRACT_PROMPT),
                ("user", user_text),
            ])
            raw = resp.content.strip().strip("```json").strip("```").strip()
            extracted = json.loads(raw)
            if isinstance(extracted, dict) and extracted:
                self.update_profile(extracted)
                logger.info(f"[{self.username}] 更新玩家画像: {extracted}")
                return extracted
        except Exception as e:
            logger.debug(f"画像抽取跳过或失败: {e}")
        return {}

    def format_context(self, session_id: str | None = None) -> str:
        """上下文格式化：全局长期画像 + 当前会话近期消息。"""
        profile = self.get_profile()
        recent = self.get_recent_messages(limit=8, session_id=session_id)
        profile_str = json.dumps(profile, ensure_ascii=False) if profile else "暂无记录"
        history_str = "\n".join([f"{m['role']}: {m['content'][:160]}" for m in recent]) or "无"
        return f"【玩家长期画像】：{profile_str}\n【近期对话】：\n{history_str}"

    def clear_session_messages(self, session_id: str):
        """仅清空指定会话内的消息，保留会话条目与玩家画像。"""
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "DELETE FROM chat_messages WHERE username = %s AND session_id = %s",
                    (self.username, session_id),
                )
                cur.execute(
                    "UPDATE chat_sessions SET title = '新对话', updated_at = CURRENT_TIMESTAMP WHERE username = %s AND id = %s",
                    (self.username, session_id),
                )
        finally:
            conn.close()

    def clear_all_messages(self):
        """清空用户所有会话和消息，保留长期玩家画像。"""
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM chat_messages WHERE username = %s", (self.username,))
                cur.execute("DELETE FROM chat_sessions WHERE username = %s", (self.username,))
        finally:
            conn.close()

    def clear(self):
        """清空用户全部会话历史与长期玩家画像（兼容 CLI clear 命令）。"""
        conn = self._conn()
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM chat_messages WHERE username = %s", (self.username,))
                cur.execute("DELETE FROM chat_sessions WHERE username = %s", (self.username,))
                cur.execute("DELETE FROM player_profiles WHERE username = %s", (self.username,))
        finally:
            conn.close()
