"""项目内三个同步 A2A 服务共用的单次任务调用。"""
import requests
from python_a2a import Message, MessageRole, Task, TextContent


def send_task(base_url: str, query: str, timeout: float = 120, *, metadata: dict | None = None) -> str:
    # 服务端可能仍在处理已超时的请求，不能换路径重复提交。
    root = base_url.rstrip("/").removesuffix("/a2a")
    message = Message(role=MessageRole.USER, content=TextContent(text=query))
    task = Task(message=message.to_dict())
    response = requests.post(
        f"{root}/a2a/tasks/send", json=task.to_dict(),
        timeout=(5, timeout), allow_redirects=False,
    )
    response.raise_for_status()
    result = response.json()
    if result.get("id") != task.id:
        raise ValueError("A2A 响应任务 ID 不匹配")
    state = result.get("status", {}).get("state")
    if state != "completed":
        raise ValueError(f"A2A 任务未完成，状态为 {state}")
    texts = [
        part["text"]
        for artifact in result.get("artifacts", [])
        for part in artifact.get("parts", [])
        if part.get("type") == "text" and isinstance(part.get("text"), str)
    ]
    answer = "\n".join(texts).strip()
    if not answer:
        raise ValueError("A2A 任务未返回文本")
    if metadata is not None:
        for artifact in result.get("artifacts", []):
            for part in artifact.get("parts", []):
                if part.get("type") == "data" and isinstance(part.get("data"), dict):
                    metadata.update(part["data"])
    return answer
