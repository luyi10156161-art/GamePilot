# GamePilot 后端多会话历史记录改造说明

本文档详细说明在接入新版可折叠三栏前端（含左侧独立历史对话栏）过程中，后端针对**历史对话记录与记忆系统**修改了哪些文件、为什么要这样修改，以及底层具体是如何实现的。

---

## 一、为什么要修改？（原有单流历史机制的 4 个核心痛点）

在改造前，后端虽然已经通过 MySQL 的 `chat_messages` 表存储了聊天记录，但仅面向命令行（CLI）和单页极简 Demo 设计，存在以下 4 个限制：

1. **所有对话混成单条扁平流，无法「新建对话」或分主题回看**  
   原 `chat_messages` 表只有 `(id, username, role, content, created_at)`，没有会话维度（`session_id`）。同一账号的所有提问全部追加在同一个列表里，前端无法实现类似主流 AI 助手的「新建对话 / 切换历史会话 / 重命名 / 单条删除」。
2. **不同游戏话题的短期上下文互相“串味”**  
   原 `PlayerMemory.get_recent_messages(limit=8)` 直接按 `username` 取最近 8 条消息拼入意图识别上下文。当玩家先聊《云顶之弈》阵容，随后想开启新话题问「这个怎么配装」或聊《黑神话：悟空》时，旧话题的短期对话会干扰新话题的意图拆解。
3. **刷新或切回历史对话后，A2A 协作轨迹与商品卡片全部丢失**  
   原表只存纯文本 `content`。而 GamePilot 的核心亮点是每轮回复附带的 **A2A 多智能体耗时链路（`traces`）** 与 **可点击下单的自营商品卡片（`cards`）**。如果不随消息持久化结构化元数据，一旦刷新网页或切回历史会话，右侧轨迹面板和消息底部的商品卡片就会消失。
4. **多模态截图解析文本会污染历史回显**  
   接入多模态游戏截图识图（`/api/chat/vision-stream`）后，视觉模型会生成一段结构化的 `【游戏截图视觉识别结果】` 注入给下游 A2A 代理。如果直接把拼接后的内部长 Prompt 写入 `chat_messages.content`，用户刷新历史对话时就会看到大段内部系统提示词，体验割裂。

---

## 二、修改了哪里？（涉及文件与改动清单）

本次改造严格遵循**最小侵入与 100% 向下兼容**原则（命令行入口 [main.py](../main.py) 与 3 个 A2A Server / 双 MCP Server **无需修改任何一行代码**），共涉及以下 4 个文件：

| 文件路径 | 所属层级 | 核心改动内容 |
| :--- | :--- | :--- |
| [scripts/init_mysql.sql](../scripts/init_mysql.sql#L18-L41) | 数据库初始化脚本 | 新增 `chat_sessions` 会话主表；为 `chat_messages` 表新增 `session_id`、`meta_json` 两列及联合索引 `idx_user_session (username, session_id, id)`。 |
| [core/memory.py](../core/memory.py) | 记忆与持久化核心层 | ① 新增 `_ensure_schema()` 启动时自动幂等建表与在线扩列；<br/>② 新增 `_migrate_legacy_messages()` 自动将旧库无 `session_id` 的消息归档为历史会话；<br/>③ 新增会话 CRUD（`list_sessions` / `create_session` / `rename_session` / `delete_session` / `get_session_messages`）；<br/>④ `add_message()` 支持写入 `session_id` 与 `meta_json`，并在新会话首轮提问时自动提取标题；<br/>⑤ `format_context(session_id)` 实现**短期对话按会话隔离 + 长期玩家画像跨会话全局共享**。 |
| [core/chat_service.py](../core/chat_service.py#L103-L280) | 核心编排协调层 | `chat_stream()` 新增可选参数 `session_id`、`display_user_input`、`user_meta`、`pre_traces`；首轮自动命名后向前端推送 `{"type": "session", ...}` SSE 事件；回合结束时将该轮累积的 `traces`、`cards`、`route_mode` 一并存入 `assistant` 消息的 `meta_json`。 |
| [api_server.py](../api_server.py#L148-L320) | FastAPI 接口网关层 | 新增 `/api/sessions` 多会话管理接口族（列表、新建、重命名、删除、按会话拉取消息）；升级 `/api/chat/stream`、`/api/chat/vision-stream` 与 `/api/memory` 支持 `session_id` 与精细化清空范围（仅清当前会话 vs 重置全部记忆）。 |

---

## 三、具体是怎么实现的？（五大核心机制详解）

### 1. 整体流转时序

```mermaid
sequenceDiagram
    participant UI as "Vue 3 前端 (左栏历史 + 中栏对话)"
    participant API as "FastAPI (api_server.py)"
    participant CS as "ChatService (chat_service.py)"
    participant Mem as "PlayerMemory (memory.py)"
    participant DB as "MySQL (chat_sessions / chat_messages / player_profiles)"

    UI->>API: "GET /api/sessions (页面初始化)"
    API->>Mem: "list_sessions()"
    Mem->>DB: "检查并自动归档旧版无 session_id 消息 + 查询会话列表"
    DB-->>UI: "返回按 updated_at 倒序的历史会话列表"

    UI->>API: "POST /api/chat/stream { message, session_id }"
    API->>Mem: "ensure_session(session_id)"
    API->>CS: "chat_stream(message, session_id)"
    CS->>Mem: "format_context(session_id) 读取全局画像 + 当前会话近 8 条消息"
    CS->>Mem: "add_message('user', stored_user_text, session_id, user_meta)"
    Mem->>DB: "写入用户消息；若标题仍为'新对话'则自动截取前 26 字更新标题"
    CS-->>UI: "SSE 推送 { type: 'session', session } (左栏实时刷新标题)"
    CS-->>UI: "SSE 依次推送 profile / trace / token / cards"
    CS->>Mem: "add_message('assistant', full_answer, session_id, meta={ traces, cards, route_mode })"
    Mem->>DB: "持久化回复正文 + 本轮轨迹与商品卡片 JSON"
    CS-->>UI: "SSE 推送 { type: 'done' }"
```

---

### 2. 机制一：零停机幂等在线升级与旧数据无损迁移

很多项目改表结构时要求开发者删掉 Docker 数据卷重建数据库，这会导致之前测试积累的账号、画像和订单丢失。为此，我们在 [core/memory.py](../core/memory.py#L40-L120) 中实现了两层保护：

1. **进程级幂等表结构自检（`_ensure_schema`）**：  
   服务启动首次实例化 `PlayerMemory` 时，自动执行 `CREATE TABLE IF NOT EXISTS chat_sessions ...`，并查询 `INFORMATION_SCHEMA.COLUMNS` 检查 `chat_messages` 是否已包含 `session_id` 和 `meta_json` 字段。若检测到旧版表结构，自动执行 `ALTER TABLE chat_messages ADD COLUMN ...` 与联合索引创建，全程无需人工干预。
2. **旧版扁平记录自动归档（`_migrate_legacy_messages`）**：  
   当用户调用 `list_sessions()` 时，系统会检查该用户是否存在 `session_id IS NULL` 的历史遗留消息。如果存在：
   - 取最早一条用户提问的前 26 个字符作为会话标题（若无则命名为 `"历史对话记录"`）；
   - 自动插入一条 `chat_sessions` 记录；
   - 执行 `UPDATE chat_messages SET session_id = %s WHERE username = %s AND session_id IS NULL`，将旧消息无缝挂载到该会话下，**历史数据零丢失**。

---

### 3. 机制二：「短期对话按会话隔离 + 长期画像跨会话共享」双层记忆

在 [core/memory.py](../core/memory.py#L317-L338) 与 [core/memory.py](../core/memory.py#L397-L403) 中，我们将短期记忆与长期记忆做了清晰的职责切分：

- **短期对话历史（按 `session_id` 严格隔离）**：
  ```python
  if session_id:
      cur.execute(
          "SELECT role, content FROM chat_messages WHERE username = %s AND session_id = %s ORDER BY id DESC LIMIT %s",
          (self.username, session_id, limit),
      )
  ```
  当玩家点击「+ 新建对话」切换到新会话时，`get_recent_messages` 只读取新会话下的消息，彻底杜绝跨话题串味。
- **长期玩家画像（按 `username` 全局共享）**：
  `player_profiles` 表依然以 `(username, memory_key)` 作为唯一键。玩家在会话 A 中提到过自己是 `RTX 4060 笔记本`、`16G`、`手残逃课流`，新建会话 B 直接问「我带得动影之刃吗，怎么配技能链」时，`format_context(session_id)` 依然会自动注入全局长期画像，无需重复自报配置。
- **删除隔离**：
  删除单条历史会话（`DELETE /api/sessions/{id}`）或清空当前会话（`DELETE /api/memory?scope=chat&session_id=...`）时，只清理对应会话的 `chat_messages` / `chat_sessions`，绝不误删 `player_profiles`；只有用户明确点击「重置全部记忆」（`scope=all`）才会连同长期画像一并清空。

---

### 4. 机制三：首句提问自动命名与 SSE 实时同步

在 [core/memory.py](../core/memory.py#L244-L286) 的 `add_message()` 中：
- 新建空白会话时默认标题为 `"新对话"`；
- 当该会话写入第一条 `role == "user"` 的消息时，后端自动检测 `srow["title"] in ("新对话", "")`，调用 `_summarize_title(content)` 清洗空白符并截取前 26 个字符更新 `chat_sessions.title` 与 `updated_at`；
- [core/chat_service.py](../core/chat_service.py#L126-L134) 拿到更新后的会话对象后，立即向 SSE 流产出一个首帧事件：
  ```json
  {
    "type": "session",
    "session": {
      "id": "9f82c1...",
      "title": "4060笔记本16G内存带得动黑神话吗？如果能流畅…",
      "message_count": 1,
      "created_at": "2026-12-16 23:10:02",
      "updated_at": "2026-12-16 23:10:05"
    }
  }
  ```
  前端 Pinia `useChatStore` 收到该事件后，无需额外轮询 `GET /api/sessions`，左侧历史对话栏标题与置顶顺序即可在毫秒级实时刷新。

---

### 5. 机制四：回合元数据（`meta_json`）持久化与多模态历史净化

为了让历史会话恢复时**完整重现当时的智能体决策过程与商城闭环**，我们在 [core/chat_service.py](../core/chat_service.py#L136-L276) 中做了两项设计：

1. **Assistant 消息附带 `traces` 与 `cards` 元数据**：
   在 `chat_stream` 执行过程中，`turn_traces` 列表按顺序收集多模态视觉解析、意图识别路由、Planner Step 1/2 或并行 A2A 节点的耗时字典；流式生成结束入库时：
   ```python
   self.memory.add_message(
       "assistant",
       full_answer,
       session_id=session_id,
       meta={"traces": turn_traces, "cards": cards, "route_mode": mode},
   )
   ```
   当用户刷新页面或点击左侧任意历史会话时，`GET /api/sessions/{id}/messages` 会自动反序列化 `meta_json` 返回给前端——不仅历史商品卡片可以继续点击下单，点击任意历史回复右上角的「轨迹」按钮还能在右栏回看当轮的 A2A 节点耗时。
2. **多模态输入区分「模型增强输入」与「历史展示输入」（`display_user_input`）**：
   在 [api_server.py](../api_server.py#L296-L320) 的 `/api/chat/vision-stream` 中：
   - 送入 `ChatService` 意图识别与子代理的是拼接了视觉摘要的 `enriched_query`；
   - 存入 `chat_messages.content` 的则是干净的玩家原话 `display_user_input`；
   - 图片本身**不将数 MB 的 Base64 塞进 MySQL**，仅在 `user_meta` 中记录轻量结构 `{"has_image": true, "image_name": "tft.png", "vision_summary": "..."}`，既保持数据库轻量高速，又能在前端历史气泡中清晰展示「已附游戏截图」标签。
   - 同时画像抽取器 `extract_and_save_profile` 仅对 `stored_user_text`（玩家真实自述）执行，避免把视觉模型的客观画面描述误识别成玩家个人属性。

---

### 6. 机制五：CLI 与旧版调用 100% 向下兼容

在 `PlayerMemory` 与 `ChatService.chat_stream` 中，`session_id`、`display_user_input`、`user_meta`、`pre_traces` 全部设有默认值 `None`：
- 直接运行命令行模式 `python main.py` 时，`service.chat_stream(user_input)` 无需传入 `session_id`，行为与改造前完全一致；
- 旧版 `GET /api/history` 接口同样予以保留，内部通过 `ensure_session(session_id)` 自动定位到最近活跃会话返回消息。

---

## 四、多会话相关 API 接口速查表

所有接口均需携带请求头 `Authorization: Bearer <JWT_TOKEN>`：

| 方法与路径 | 用途 | 请求参数 / Body | 返回结构示例 |
| :--- | :--- | :--- | :--- |
| `GET /api/sessions` | 获取当前用户全部历史会话（自动触发旧数据迁移） | 无 | `{ "sessions": [{ "id", "title", "message_count", "created_at", "updated_at" }] }` |
| `POST /api/sessions` | 新建空白对话会话 | `{ "title": "新对话" }`（可选） | `{ "session": { "id", "title", "message_count": 0, ... } }` |
| `PATCH /api/sessions/{id}` | 手动重命名指定历史会话 | `{ "title": "黑神话虎先锋逃课" }` | `{ "session": { ... } }` |
| `DELETE /api/sessions/{id}` | 删除单条历史会话及其消息（保留玩家画像） | 路径参数 `id` | `{ "success": true, "session_id": "..." }` |
| `GET /api/sessions/{id}/messages` | 拉取指定会话完整消息列表（含轨迹与商品卡 `meta`） | `?limit=100` | `{ "session": {...}, "messages": [{ "id", "role", "content", "meta", "created_at" }] }` |
| `DELETE /api/memory` | 清空当前会话消息或重置全部记忆 | `?scope=chat&session_id=...` 或 `?scope=all` | `{ "success": true, "scope": "chat" }` |
| `POST /api/chat/stream` | 文本 SSE 流式对话（绑定会话） | `{ "message": "...", "session_id": "..." }` | `text/event-stream`（`session` / `profile` / `trace` / `token` / `cards` / `done`） |
| `POST /api/chat/vision-stream` | 多模态游戏截图 + 文本 SSE 流式对话 | `FormData(image, message, session_id)` | `text/event-stream`（首条推送 `多模态视觉解析 (VL)` 轨迹，随后同上） |
