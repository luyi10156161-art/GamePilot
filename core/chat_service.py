import json
import re
import time
from datetime import date
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Generator
from core.a2a_client import send_task
from langchain_openai import ChatOpenAI

from config import Config
from create_logger import get_logger
from core.memory import PlayerMemory
from services.tft_guides import wants_recent_comps
from core.main_prompts import INTENT_SYSTEM_PROMPT, FINAL_SYNTHESIS_PROMPT

logger = get_logger("ChatService")


class ChatService:
    """每个登录的用户都有一个 ChatService 实例，独立协调多会话与多代理服务。"""

    def __init__(self, username: str):
        self.username = username
        self.conf = Config()
        self.memory = PlayerMemory(username)

        self.fast_llm = ChatOpenAI(
            model=self.conf.fast_model,
            api_key=self.conf.llm_api_key,
            base_url=self.conf.llm_base_url,
            temperature=0.0,
            # 关闭思考模式，将意图识别/画像抽取延迟压到 0.5s 以内
            extra_body={"enable_thinking": False},
        )
        self.main_llm = ChatOpenAI(
            model=self.conf.main_model,
            api_key=self.conf.llm_api_key,
            base_url=self.conf.llm_base_url,
            temperature=self.conf.temperature,
            extra_body={"enable_thinking": False},
        )

        self.agent_urls = {
            "GameMarketAssistant": self.conf.market_agent_url,
            "GameGuideAssistant": self.conf.guide_agent_url,
            "GameCommerceAssistant": self.conf.commerce_agent_url,
        }

    def _recognize_intent(self, user_input: str, context: str) -> dict:
        """意图识别"""
        prompt = f"{context}\n\n【用户最新提问】：{user_input}"
        resp = self.fast_llm.invoke([
            ("system", INTENT_SYSTEM_PROMPT + f"\n今天是 {date.today()}。保留时效词，不要推测年份或赛季。"),
            ("user", prompt),
        ])

        raw = resp.content.strip()
        match = re.search(r"\{.*\}", raw, re.S)
        if not match:
            return {
                "intents": ["guide"],
                "has_dependency": False,
                "user_queries": {"guide": user_input},
                "follow_up_message": "",
            }
        return json.loads(match.group(0))

    def _call_a2a_agent(self, intent: str, sub_query: str, *, metadata=None) -> tuple[str, str, float, bool]:
        """封装单个 A2A 代理调用"""
        agent_name = self.conf.intent_agent_map.get(intent, "GameGuideAssistant")
        t0 = time.perf_counter()
        try:
            result = send_task(self.agent_urls[agent_name], sub_query, metadata=metadata)
            elapsed = round(time.perf_counter() - t0, 2)
            return agent_name, result, elapsed, True
        except Exception as e:
            elapsed = round(time.perf_counter() - t0, 2)
            logger.error(f"调用{agent_name}失败: {e}")
            return agent_name, f"（{agent_name} 暂时不可用）", elapsed, False

    @staticmethod
    def _profile_hint(profile: dict, intents: list[str]) -> str:
        # 具体游戏和进度由路由阶段按当前问题消解，不向专家和汇总模型转发整份历史。
        keys = set()
        if "market" in intents:
            keys.update(("gpu", "ram"))
        if "guide" in intents or "commerce" in intents:
            keys.add("play_style")
        return json.dumps({k: v for k, v in profile.items() if k in keys}, ensure_ascii=False)

    @staticmethod
    def _extract_product_cards(texts: list[str]) -> tuple[list[dict], list[str]]:
        """商品卡片提取与文本清洗"""
        cards = []
        cleaned_texts = []
        pattern = re.compile(r"\[\[PRODUCT_CARDS\]\](.*?)\[\[/PRODUCT_CARDS\]\]", re.S)
        for txt in texts:
            for match in pattern.findall(txt):
                try:
                    arr = json.loads(match.strip())
                    if isinstance(arr, list):
                        cards.extend(arr)
                except Exception:
                    pass
            cleaned_texts.append(pattern.sub("", txt).strip())

        seen = set()
        unique_cards = []
        for c in cards:
            cid = c.get("id")
            if cid not in seen:
                seen.add(cid)
                unique_cards.append(c)
        return unique_cards, cleaned_texts

    def chat_stream(
        self,
        user_input: str,
        session_id: str | None = None,
        display_user_input: str | None = None,
        user_meta: dict | None = None,
        pre_traces: list[dict] | None = None,
    ) -> Generator[dict, None, None]:
        """
        流式对话生成器，按顺序产出事件字典供 SSE / CLI 消费：
        - {"type": "session", "session": {...}}          (Web 多会话模式自动建会话/更新标题)
        - {"type": "trace", "step": "...", "detail": "...", "elapsed": 0.42}
        - {"type": "profile", "data": {...}, "updated_keys": [...]}
        - {"type": "token", "content": "..."}
        - {"type": "cards", "products": [...]}
        - {"type": "done"}
        """
        # 拉取当前玩家的跨会话长期画像及当前会话最近 8 条对话记录
        context = self.memory.format_context(session_id=session_id)

        # 将用户对话写入短期对话历史（多模态场景仅存入简洁提问与附件元信息）
        stored_user_text = (display_user_input if display_user_input is not None else user_input).strip()
        updated_session = self.memory.add_message(
            "user",
            stored_user_text,
            session_id=session_id,
            meta=user_meta,
        )
        if updated_session:
            yield {"type": "session", "session": updated_session}

        turn_traces: list[dict] = list(pre_traces or [])

        # 1. 意图识别
        t0 = time.perf_counter()
        intent_res = self._recognize_intent(user_input, context)
        t_intent = round(time.perf_counter() - t0, 2)

        raw_intents = intent_res.get("intents") or []
        intents = list(dict.fromkeys(i for i in raw_intents if i in ("market", "guide", "commerce")))
        user_queries = intent_res.get("user_queries") or {}
        memory_reply = intent_res.get("memory_reply") or ""
        gated = set(intent_res.get("requires_smooth") or []) & {"guide", "commerce"}
        if gated and "market" not in intents:
            intents.insert(0, "market")
        has_dep = "market" in intents and (bool(gated) or intent_res.get("has_dependency") is True)
        # 保留原问题中的时效和版本限制，避免模型改写时补入历史年份。
        if "guide" in intents and wants_recent_comps(user_input):
            user_queries["guide"] = user_input
        follow_up = intent_res.get("follow_up_message", "")

        # 抽取并保存跨会话用户画像（仅从用户原始表达抽取，避免把视觉解析模板当成玩家自述）
        extract_source = stored_user_text or user_input
        new_profile = self.memory.extract_and_save_profile(extract_source)
        if new_profile:
            yield {
                "type": "profile",
                "data": self.memory.get_profile(),
                "updated_keys": list(new_profile.keys()),
            }

        # 判定路由模式并推送首条轨迹事件
        mode = "Planner 规划通道（含依赖）" if (has_dep and len(intents) > 1) else "快速通道（直连/并行）"
        t_ev = {
            "type": "trace",
            "step": "意图识别与路由",
            "detail": f"识别意图: {intents} | 路由模式: {mode}",
            "elapsed": t_intent,
        }
        turn_traces.append(t_ev)
        yield t_ev

        # 超出范围或需要追问
        if not intents or (follow_up and "out_of_scope" not in raw_intents and not memory_reply):
            reply = memory_reply or follow_up or "抱歉，我是专注于游戏行情、配置评估、攻略配装与商城服务的 GamePilot，请告诉我你想了解的游戏问题。"
            self.memory.add_message(
                "assistant",
                reply,
                session_id=session_id,
                meta={"traces": turn_traces, "cards": [], "route_mode": mode},
            )
            yield {"type": "token", "content": reply}
            yield {"type": "done"}
            return

        # 2. 按照路由模式调度 A2A Agent 群
        agent_outputs: dict[str, str] = {}
        profile = self.memory.get_profile()
        skipped = []

        def query_for(intent):
            hint = self._profile_hint(profile, [intent])
            return f"{user_queries.get(intent) or user_input}（玩家画像参考：{hint}）"

        if has_dep and "market" in intents and len(intents) > 1:
            # --- 规划通道：先执行前置依赖 market（价格/配置评估） ---
            metadata = {}
            agent_name, mkt_ans, elapsed, ok = self._call_a2a_agent("market", query_for("market"), metadata=metadata)
            agent_outputs[agent_name] = mkt_ans
            remaining = [i for i in intents if i != "market"]
            smooth = metadata.get("can_run_smoothly") if ok else None
            if smooth is not True:
                skipped = [i for i in remaining if i in gated]
                remaining = [i for i in remaining if i not in gated]
            detail = "前置评估完成" if ok else "前置评估失败"
            if skipped:
                reason = "未达到流畅要求" if smooth is False else "未能确认流畅度"
                labels = "、".join("攻略" if i == "guide" else "商城" for i in skipped)
                detail += f"；{reason}，跳过{labels}任务"
            step1_ev = {
                "type": "trace",
                "step": f"Planner Step 1 -> {agent_name}",
                "detail": detail,
                "elapsed": elapsed,
            }
            turn_traces.append(step1_ev)
            yield step1_ev

            # 再并行执行后续依赖代理（guide / commerce），注入 Step 1 结论
            with ThreadPoolExecutor(max_workers=3) as pool:
                futures = {}
                for it in remaining:
                    sub_q = (
                        f"{query_for(it)}\n"
                        f"【前置评估结论】：{mkt_ans[:400]}"
                    )
                    futures[pool.submit(self._call_a2a_agent, it, sub_q)] = it
                for fut in as_completed(futures):
                    a_name, ans, el, ok = fut.result()
                    agent_outputs[a_name] = ans
                    step2_ev = {
                        "type": "trace",
                        "step": f"Planner Step 2 -> {a_name}",
                        "detail": "子任务执行完成" if ok else "子任务调用失败",
                        "elapsed": el,
                    }
                    turn_traces.append(step2_ev)
                    yield step2_ev
        else:
            # --- 快速通道：单意图直连或多意图全并行 ---
            with ThreadPoolExecutor(max_workers=3) as pool:
                futures = {}
                for it in intents:
                    sub_q = query_for(it)
                    futures[pool.submit(self._call_a2a_agent, it, sub_q)] = it

                for fut in as_completed(futures):
                    a_name, ans, el, ok = fut.result()
                    agent_outputs[a_name] = ans
                    par_ev = {
                        "type": "trace",
                        "step": f"A2A 并行调用 -> {a_name}",
                        "detail": "子任务执行完成" if ok else "子任务调用失败",
                        "elapsed": el,
                    }
                    turn_traces.append(par_ev)
                    yield par_ev

        # 引用、日期和无法核实的结论原样传递，避免二次生成把它改写成当前 T0。
        guide_reply = ""
        if "guide" in intents and "guide" not in skipped and wants_recent_comps(user_queries.get("guide", user_input)):
            guide_reply = agent_outputs.pop("GameGuideAssistant", "")
            if not agent_outputs:
                self.memory.add_message(
                    "assistant",
                    guide_reply,
                    session_id=session_id,
                    meta={"traces": turn_traces, "cards": [], "route_mode": mode},
                )
                yield {"type": "token", "content": guide_reply}
                yield {"type": "done"}
                return

        # 3. 提取商品卡片
        cards, cleaned_list = self._extract_product_cards(list(agent_outputs.values()))
        if "commerce" in skipped:
            cards = []
        merged_evidence = "\n\n".join(
            [f"### [{name} 返回结果]\n{txt}" for name, txt in zip(agent_outputs.keys(), cleaned_list)]
        )

        # 4. 主力模型流式汇总输出
        synth_prompt = (
            f"【玩家画像】：{self._profile_hint(profile, [i for i in intents if i not in skipped])}\n"
            f"【玩家提问】：{user_input}\n\n"
            f"{merged_evidence}"
        )
        if memory_reply:
            synth_prompt += f"\n【本会话记忆结论】{memory_reply}"
        if skipped:
            synth_prompt += f"\n【主控执行限制】{detail}"
        full_answer = ""
        if guide_reply:
            full_answer = guide_reply + "\n\n"
            yield {"type": "token", "content": full_answer}
            synth_prompt += "\n攻略部分已单独展示，仅回答其他子任务，不要补充阵容。"
        for chunk in self.main_llm.stream([
            ("system", FINAL_SYNTHESIS_PROMPT + f"\n今天是 {date.today()}。"),
            ("user", synth_prompt),
        ]):
            if chunk.content:
                full_answer += chunk.content
                yield {"type": "token", "content": chunk.content}

        self.memory.add_message(
            "assistant",
            full_answer,
            session_id=session_id,
            meta={"traces": turn_traces, "cards": cards, "route_mode": mode},
        )

        if cards:
            yield {"type": "cards", "products": cards}
        yield {"type": "done"}
