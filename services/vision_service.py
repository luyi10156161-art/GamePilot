import base64
from openai import OpenAI
from config import Config
from create_logger import get_logger

logger = get_logger("VisionService")

VISION_SYSTEM_PROMPT = """你是资深游戏视觉解析专家，擅长识别《黑神话：悟空》《影之刃》《云顶之弈》及其他 PC 游戏的界面截图。
请根据玩家上传的游戏截图，精准提取关键游戏局面信息（不超过 250 字），输出结构化要点：
1. 识别出的游戏名称（如《云顶之弈》《黑神话：悟空》《影之刃》等）
2. 画面核心元素：
   - 若是《云顶之弈》：当前阶段/人口/血量/金币、场上主要棋子与羁绊、备战席散件装备
   - 若是《黑神话：悟空》：当前所在章节/Boss 名称、玩家当前武器/法术/精魄/血蓝状态
   - 若是《影之刃》：职业、上下技能链顺序、链子冷却 CD、装配的核心心法
   - 若是硬件配置/商店截图：显卡/内存型号或游戏价格
3. 发现的明显问题或关键线索。
不要臆造看不清的内容，只陈述画面中能确认的信息。"""


def analyze_game_screenshot(image_bytes: bytes, mime_type: str, user_question: str = "") -> str:
    """调用支持视觉理解的百炼模型（qwen3.7-plus / qwen3.8-flash）解析游戏截图。"""
    conf = Config()
    client = OpenAI(api_key=conf.llm_api_key, base_url=conf.llm_base_url)

    b64 = base64.b64encode(image_bytes).decode("utf-8")
    data_url = f"data:{mime_type};base64,{b64}"

    user_prompt = (
        f"玩家附带提问：{user_question}\n请提取这张游戏截图中的关键局面信息，供后续攻略与配装专家分析。"
        if user_question
        else "请提取这张游戏截图中的关键局面信息，供后续攻略与配装专家分析。"
    )

    resp = client.chat.completions.create(
        model=conf.main_model,
        messages=[
            {"role": "system", "content": VISION_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": data_url}},
                    {"type": "text", "text": user_prompt},
                ],
            },
        ],
        temperature=0.1,
    )
    summary = (resp.choices[0].message.content or "").strip()
    logger.info(f"视觉解析完成: {summary[:100]}...")
    return summary
