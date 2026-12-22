"""攻略与商城必须先检索，后续轮次允许模型直接回答。"""
from langchain.agents.middleware import wrap_model_call


@wrap_model_call
async def require_first_tool(request, handler):
    if request.messages[-1].type == "human":
        request = request.override(tool_choice="required")
    return await handler(request)
