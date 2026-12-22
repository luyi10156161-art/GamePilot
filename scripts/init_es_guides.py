import sys
from pathlib import Path
from elasticsearch import Elasticsearch
from openai import OpenAI

sys.path.append(str(Path(__file__).parent.parent))
from config import Config
from services.es_rag_service import GUIDE_FIELDS

# 精选三款示范游戏的深度结构化攻略语料（你后续可随时扩充更多文档）
SEED_GUIDES = [
    # ================= 《黑神话：悟空》 =================
    {
        "doc_id": "bmw_001",
        "game_name": "黑神话：悟空",
        "category": "boss_guide",
        "difficulty_tag": "手残友好,逃课轮椅",
        "title": "黑神话：悟空 第二回【虎先锋】手残稳健逃课打法攻略",
        "tags": "虎先锋 第二回 卧虎寺 血池 老虎 铜头铁臂 定身术 立棍 聚形散气 逃课 手残",
        "version": "1.0.x",
        "content": (
            "【Boss 痛点】卧虎寺血池的虎先锋攻击欲望极高，具备快慢刀拳击、拔刀斩（居合）以及石化反击（铜头铁臂）。\n"
            "【手残稳健配置】\n"
            "1. 棍法：主点【立棍】（爬上棍子可躲避地面大部分横扫与血浪）或【劈棍】蓄力重击。\n"
            "2. 法术：定身术 + 聚形散气（隐身躲必杀/喝药保命）+ 广智变身（火刀输出且自带额外血条）。\n"
            "3. 精魄：幽魂（大头，开局撞一下高额削韧且加防御）。\n"
            "【实战逃课节奏】\n"
            "- 开局不要急着冲，先等他跳劈落地后交【定身术】，打满一套轻击接【幽魂】头槌。\n"
            "- 虎先锋进入铜头铁臂（身体变石头发白光）时立刻停手，绝对不要硬打否则会被弹反重创。\n"
            "- 看到他收刀蓄力准备瞬移居合斩时，直接按【聚形散气】隐身规避，趁他打假身时绕后蓄力重棍。\n"
            "- 半血后直接变身【广智】贴脸闪避+重击挂灼烧，基本可无脑压低至残血收尾。"
        ),
    },
    {
        "doc_id": "bmw_002",
        "game_name": "黑神话：悟空",
        "category": "boss_guide",
        "difficulty_tag": "手残友好,逃课轮椅",
        "title": "黑神话：悟空 第一回【幽魂（大头）与白衣秀士】开荒新手逃课指南",
        "tags": "幽魂 大头 白衣秀士 黑风山 第一回 开荒 定身术 广智 前期",
        "version": "1.0.x",
        "content": (
            "【幽魂（大头）逃课思路】\n"
            "1. 先绕开幽魂去左边打败【广智】，拿到变身法术【赤潮】后再回头打幽魂会简单十倍。\n"
            "2. 幽魂惧怕高削韧：轻攻击打满最后一段或蓄力重击可以直接把它打倒地，利用场地里的石柱卡住它的龟派气功。\n"
            "【白衣秀士两阶段打法】\n"
            "1. 一阶段人形拉开中距离，引诱他突刺，向左/右闪避后偷 2 刀，不要贪刀。\n"
            "2. 二阶段化蛇后会在水中持续回血，务必保留【广智变身】和【定身术】留到二阶段爆发压死，避免拖入持久战。"
        ),
    },
    {
        "doc_id": "bmw_003",
        "game_name": "黑神话：悟空",
        "category": "build_guide",
        "difficulty_tag": "逃课轮椅,版本T0",
        "title": "黑神话：悟空 中后期无脑轮椅流派【禁字法平A流 & 芭蕉扇无限控流】配装",
        "tags": "轮椅流 配装 禁字法 芭蕉扇 黄金套 聚形散气 识破 大圣残躯 二郎神",
        "version": "1.0.x",
        "content": (
            "【流派一：芭蕉扇+黄金套无限控制轮椅流（专治二郎神/大圣残躯）】\n"
            "- 核心装备：黄金套装（暴击/打元气极快）+ 法宝【芭蕉扇】+ 精魄【百目真人】或【幽魂】。\n"
            "- 核心循环：开局吹芭蕉扇持续硬直破架势条 → 棍花疯狂攒元气与棍势 → 切定身术接蓄力重棍 → 元气又满了继续吹扇子，大幅降低操作压力。\n"
            "【流派二：禁字法暴力数值流】\n"
            "- 适合不想记复杂法术按键的玩家：进图前穿加蓝上限的珍玩，开启【禁字法】把所有法力转化为超高攻击与暴击率，纯靠翻滚+重棍两三棒解决战斗。"
        ),
    },
    # ================= 《影之刃》 =================
    {
        "doc_id": "pbz_001",
        "game_name": "影之刃",
        "category": "build_guide",
        "difficulty_tag": "手残友好,新手开荒",
        "title": "影之刃 新手开荒必看【核心心法羁绊与技能链构筑思路】",
        "tags": "影之刃 技能链 心法 魔堡故人 芳华邪后 暗夜飘香 冷却 破甲 开荒",
        "version": "通用核心版",
        "content": (
            "【技能链构筑黄金法则】\n"
            "1. 遵循“先破甲、后爆发”：链子前半段放高破甲、产杀意技能，后半段放高倍率、消耗杀意的主力输出技能。\n"
            "2. 严控链子 CD：单条技能链冷却时间尽量压在 6~8 秒左右，上下链交替释放可实现无缝连招不卡手。\n"
            "【三大必养核心心法羁绊】\n"
            "- 怪面科技（魔堡故人 + 蛇眼 + 铁诞）：减少套装需求件数，是所有流派后期毕业的基石。\n"
            "- 万千幻术（芳华邪后 + 暗夜飘香）：大幅缩短技能链冷却，让新手告别站桩等 CD 的尴尬。\n"
            "- 永夜无边/月堡女王：提供稳定控制与破甲，极大提升高难本容错率。"
        ),
    },
    {
        "doc_id": "pbz_002",
        "game_name": "影之刃",
        "category": "boss_guide",
        "difficulty_tag": "进阶高玩,手残友好",
        "title": "影之刃 动作战斗机制详解【格挡弹反、鬼步闪避与高速连招破招指南】",
        "tags": "影之刃 影之刃零 格挡 弹反 闪避 鬼步 Boss 破招 杀气 连招",
        "version": "最新动作版",
        "content": (
            "【战斗核心三要素】\n"
            "1. 白光攻击（可格挡/弹反）：敌人武器泛白光时按住防御可轻松招架，精准时机触发弹反可大幅削减敌方杀气条（架势条）并触发处决。\n"
            "2. 红光杀招（不可格挡，必须闪避）：看到红光预警立即向侧后方触发【鬼步闪避】，完美闪避可绕至 Boss 背后直接打出一套高伤追击。\n"
            "3. 武器切换连段：主武器（如高速唐刀/短刃）负责快速积攒连击与破防，敌人失衡瞬间切换副武器（大剑/重刃或影杀技）打满爆发伤害。\n"
            "【手残保命建议】优先熟悉“防御键按住不放”应对常规快刀，把注意力全放在躲红光大招上，切忌无脑贪平 A。"
        ),
    },
    {
        "doc_id": "pbz_003",
        "game_name": "影之刃",
        "category": "build_guide",
        "difficulty_tag": "逃课轮椅,版本T0",
        "title": "影之刃 热门职业【绝影】空中无敌帧生存输出流配装推荐",
        "tags": "影之刃 绝影 魂 无敌帧 空中流 续航 吸血 轮椅 生存",
        "version": "通用核心版",
        "content": (
            "【为什么推荐新手选绝影？】\n"
            "绝影大量技能自带【无敌帧】与【夜色吸血续航】，且全程滞空作战，能天然躲避大量地面范围伤害，堪称影之刃最强轮椅容错职业。\n"
            "【推荐核心循环】\n"
            "- 上链（起手破甲+续航）：影杀 → 飞杀 → 凌空蹴 → 夜色（残血瞬间吸满）。\n"
            "- 下链（无敌帧爆发）：幻灭（主力输出）→ 瞬空杀 → 凝气之刃。\n"
            "- 装备选择：前期优先凑齐带有空中伤害加成与冷却缩减的套装，搭配唐门故事套进一步放大空中增伤。"
        ),
    },
    # ================= 《云顶之弈》 =================
    {
        "doc_id": "tft_001",
        "game_name": "云顶之弈",
        "category": "tft_comp",
        "difficulty_tag": "手残友好,版本T0",
        "title": "云顶之弈 新手稳分 T0 运营阵容【经典速八四费主C体系】通用模板",
        "tags": "云顶之弈 TFT 上分 速八 4费主C 运营节奏 经济 装备合成 前排 后排",
        "version": "当前赛季通用",
        "content": (
            "【阵容定位】稳定吃分首选，不依赖天胡三星低费卡，容错率极高。\n"
            "【标准运营节奏】\n"
            "- 2-1 拉 4 人口，2-5 拉 5 人口：用强势 2 星一二费打工卡带主 C 装备保血量，优先凑齐“2前排+2后排”标准阵型。\n"
            "- 3-2 拉 6 人口：不 D 牌，保持 50 金币吃满利息；若连败则卖血拿选秀核心散件。\n"
            "- 4-1 或 4-2 拉 8 人口大 D：一次性搜出 2 星四费主 C 和 2 星四费主坦锁定血量，随后攒钱上 9 人口补五费橙卡提上限。\n"
            "【通用装备优先级】\n"
            "- 物理主 C：羊刀 / 无尽 / 轻语 / 巨杀。\n"
            "- 法系主 C：青龙刀（或蓝霸符）+ 法爆 + 纳什之牙（或大帽）。\n"
            "- 主坦三件套：狂徒 + 板甲 + 救赎（或龙牙/反甲视全场法系/物理比例灵活合成）。"
        ),
    },
    {
        "doc_id": "tft_002",
        "game_name": "云顶之弈",
        "category": "tft_comp",
        "difficulty_tag": "逃课轮椅,手残友好",
        "title": "云顶之弈 低费赌狗无脑爽局【1/2费追三星慢D流】运营指南",
        "tags": "云顶之弈 TFT 赌狗 追三星 慢D 5人口 6人口 连胜 海克斯",
        "version": "当前赛季通用",
        "content": (
            "【适用条件】开局发牌员直接送 3~4 张同款强势 1 费或 2 费核心卡，且拿到经济类/D牌类海克斯（如棱彩门票、DD街区、英勇福袋）。\n"
            "【关键节奏避坑】\n"
            "- 赌 1 费卡：整个二阶段不点升级（F 键），3-1 打完石头人后在 4 人口大 D 一波，之后卡 50 利息在 5 人口慢 D 追三星。\n"
            "- 赌 2 费卡：正常 3-2 上 6 人口，卡 50 利息慢 D，尽量在 4-1 之前追出三星主 C 和三星主坦，否则后期打不过 4 费/95 体系。\n"
            "- 成型后直接拉人口补高羁绊或控制五费卡，中期锁血能力极强。"
        ),
    },
    {
        "doc_id": "tft_003",
        "game_name": "云顶之弈",
        "category": "tft_comp",
        "difficulty_tag": "进阶高玩,版本T0",
        "title": "云顶之弈 高上限吃鸡体系【九五至尊（速九五费拼多多）】与 PBE 美测服抢先攻略",
        "tags": "云顶之弈 TFT 九五至尊 95 五费 吃鸡 海克斯 经济 PBE 美测服 版本",
        "version": "当前赛季通用",
        "content": (
            "【九五至尊成型核心】\n"
            "1. 前期必须具备“高经济”或“高连胜血量”之一，海克斯优先拿升级咯、耐心学习、对冲基金等经济/经验强化。\n"
            "2. 4-5 至 5-1 期间直接拉 9 人口，全部替换成两星五费核心卡 + 强力功能羁绊，装备优先做通用启动装（青龙刀、正义、饮血、泰坦、窃贼手套）。\n"
            "【版本与美测服提示】\n"
            "云顶之弈每两周有一次大补丁及热修（Hotfix），具体到最新小版本的数值微调与 PBE 美测服新赛季阵容，建议结合实时联网搜索查询最新补丁公告；游玩 PBE 美测服时建议开启低延迟专线加速器避免选秀卡顿。"
        ),
    },
]


def get_embedding(client: OpenAI, text: str, model: str, dims: int) -> list[float]:
    resp = client.embeddings.create(
        model=model,
        input=text,
        dimensions=dims,
    )
    return resp.data[0].embedding


def init_es_guides():
    conf = Config()
    es = Elasticsearch(conf.es_url)
    emb_client = OpenAI(
        api_key=conf.embedding_api_key,
        base_url=conf.embedding_base_url
    )
    index_name = conf.es_guide_index

    mapping = {
        "mappings": {
            "properties": {
                "doc_id": {"type": "keyword"},
                "game_name": {"type": "keyword"},
                "category": {"type": "keyword"},
                "difficulty_tag": {"type": "text"},
                "title": {"type": "text"},
                "tags": {"type": "text"},
                "version": {"type": "keyword"},
                **GUIDE_FIELDS,
                "content": {"type": "text"},
                "content_vector": {
                    "type": "dense_vector",
                    "dims": conf.embedding_dims,
                    "index": True,
                    "similarity": "cosine",
                },
            }
        }
    }
    if es.indices.exists(index=index_name):
        es.indices.put_mapping(index=index_name, properties=GUIDE_FIELDS)
    else:
        es.indices.create(index=index_name, body=mapping)

    # 2. 逐条向量化并写入 ES
    for doc in SEED_GUIDES:
        if es.exists(index=index_name, id=doc["doc_id"]):
            continue
        embed_text = f"{doc['game_name']} | {doc['title']} | {doc['tags']} | {doc['difficulty_tag']}\n{doc['content']}"
        vec = get_embedding(emb_client, embed_text, conf.embedding_model, conf.embedding_dims)
        body = {**doc, "content_vector": vec}
        es.create(index=index_name, id=doc["doc_id"], document=body)
        print(f"  -> 已入库: [{doc['game_name']}] {doc['title']}")

    es.indices.refresh(index=index_name)
    count = es.count(index=index_name)["count"]
    print(f"🎉 ES 攻略知识库初始化完成！当前文档总数: {count}")


if __name__ == "__main__":
    init_es_guides()
