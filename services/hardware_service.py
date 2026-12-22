import json
import re

# 常见显卡性能天梯评分（基准分，100 分为 RTX 4060）
GPU_SCORE_TABLE = {
    "5090": 260, "4090": 220, "4080": 185, "4070 ti": 160, "4070 super": 150,
    "4070": 135, "4060 ti": 115, "4060": 100, "4050": 75,
    "3090": 165, "3080": 150, "3070": 120, "3060 ti": 105, "3060": 85, "3050": 58,
    "2080": 110, "2070": 95, "2060": 78, "1660": 62, "1650": 45, "1060": 50, "1050": 32,
    "7900": 180, "7800": 140, "7700": 120, "6750": 105, "6700": 98, "6600": 78, "580": 48,
    "核显": 22, "集显": 22, "iris": 22, "uhd": 15,
}

# 游戏基准需求（最低分 / 推荐流畅分 / 最低内存GB）
GAME_BENCHMARKS = {
    "黑神话": {"min_score": 50, "rec_score": 80, "high_score": 110, "min_ram": 16},
    "影之刃": {"min_score": 65, "rec_score": 95, "high_score": 130, "min_ram": 16},
    "艾尔登法环": {"min_score": 48, "rec_score": 75, "high_score": 100, "min_ram": 12},
    "赛博朋克": {"min_score": 55, "rec_score": 90, "high_score": 135, "min_ram": 16},
    "云顶之弈": {"min_score": 15, "rec_score": 30, "high_score": 50, "min_ram": 8},
}

def _estimate_gpu_score(gpu_name: str) -> int:
    text = gpu_name.lower()
    # 笔记本移动端略微折减 10%
    is_laptop = any(k in text for k in ["笔记本", "laptop", "mobile", "移动"])
    best = 60  # 未识别时给中端默认值
    # 优先匹配更长关键词（如 4060 ti 优先于 4060）
    for key in sorted(GPU_SCORE_TABLE.keys(), key=len, reverse=True):
        if key in text:
            best = GPU_SCORE_TABLE[key]
            break
    return int(best * 0.9) if is_laptop else best

def evaluate_hardware_compatibility(game_name: str, gpu: str, ram_gb: int = 16) -> str:
    """评估玩家显卡与内存运行目标游戏的流畅度与画质建议。"""
    score = _estimate_gpu_score(gpu)
    bench = {"min_score": 55, "rec_score": 85, "high_score": 115, "min_ram": 16}
    for k, v in GAME_BENCHMARKS.items():
        if k in game_name:
            bench = v
            break

    ram_ok = ram_gb >= bench["min_ram"]
    if not ram_ok:
        verdict = "内存不足（易卡顿/闪退）"
        can_run = False
        advice = f"该游戏建议至少 {bench['min_ram']}GB 内存，当前 {ram_gb}GB 建议先升级内存条。"
    elif score >= bench["high_score"]:
        verdict = "极度流畅（2K 高画质 / 满帧畅玩）"
        can_run = True
        advice = "性能充裕，可直接开启 2K 高/影视级画质 + DLSS/FSR 质量档。"
    elif score >= bench["rec_score"]:
        verdict = "流畅运行（1080P 高画质 60帧+）"
        can_run = True
        advice = "推荐 1080P 高画质 + 开启 DLSS/FSR 平衡或质量档，帧生成开启后体验极佳。"
    elif score >= bench["min_score"]:
        verdict = "勉强可玩（1080P 中低画质）"
        can_run = True
        advice = "建议降低阴影、全局光照和毛发质量，开启 DLSS/FSR 性能档以稳定 45~60 帧。"
    else:
        verdict = "性能不足（不建议本地硬抗）"
        can_run = False
        advice = "当前显卡低于最低门槛，容易掉帧卡顿，建议升级硬件或改玩轻度策略游戏（如《云顶之弈》）。"

    return json.dumps({
        "game_name": game_name,
        "player_gpu": gpu,
        "player_ram_gb": ram_gb,
        "estimated_gpu_score": score,
        "can_run_smoothly": can_run,
        "verdict": verdict,
        "settings_advice": advice,
    }, ensure_ascii=False)