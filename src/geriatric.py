#!/usr/bin/env python3
"""老年病关联层 - 将中医养生语料与现代常见老年病建立联系。

职责：
1. 定义常见老年病（高血压/糖尿病/冠心病/慢阻肺等）及其
   中医辩证证型、相关药食同源食材、关键功效词。
2. 对任意语料条目（食疗/地区食谱/茶饮/食物/健康建议）做
   老年病关联匹配，返回"对该老年病有预防/调理作用"标注及原因。
3. 对商城商品/套装做健康功效分类（主分类=老年病/中医辩证，
   辅分类=材料类型），支撑"优选食材"页的两种排列方式。

纯数据+纯函数，无IO，弱耦合。
"""

from __future__ import annotations

from typing import Any, Dict, List

# ==================== 老年病知识库 ====================
# tcm: 中医辩证/证型关键词（匹配 suitable_for / efficacy / name 文本）
# names: 现代病名/常用说法（语料中直接出现即强匹配）
# ingredients: 相关药食同源食材（匹配食材清单/商品名/描述）
# keywords: 功效文本关键词
# advice: 日常调理要点（用于展示）
# taboo: 注意事项
GERIATRIC_DISEASES: List[Dict[str, Any]] = [
    {
        "name": "高血压",
        "category": "心脑血管",
        "tcm": ["肝阳上亢", "阴虚阳亢", "肝火", "痰湿内蕴", "血瘀", "阴虚", "滋阴"],
        "names": ["高血压", "血压偏高", "血压升高", "血压不稳"],
        "ingredients": ["芹菜", "山楂", "菊花", "决明子", "海带", "玉米须", "罗布麻",
                        "黑木耳", "洋葱", "荞麦", "莲子心", "杜仲", "钩藤", "天麻", "三七花"],
        "keywords": ["降压", "平肝", "清肝", "软化血管"],
        "advice": "低盐低脂饮食，控制体重，戒烟限酒，规律作息与监测血压，适量有氧运动。",
        "taboo": ["血压过高或持续波动时应及时就医，不可仅靠食疗替代治疗。"],
    },
    {
        "name": "糖尿病",
        "category": "代谢内分泌",
        "tcm": ["阴虚燥热", "气阴两虚", "阴虚", "滋阴"],
        "names": ["糖尿病", "血糖高", "高血糖", "血糖不稳", "消渴"],
        "ingredients": ["山药", "燕麦", "苦瓜", "南瓜", "薏米", "枸杞", "黑木耳",
                        "荞麦", "葛根", "玉竹", "银耳"],
        "keywords": ["降糖", "生津"],
        "advice": "控制总热量与精制糖摄入，主食粗细搭配，少食多餐，餐后适量运动。",
        "taboo": ["含糖点心、加糖甜品需严格限量；血糖异常者定期监测，遵医嘱用药。"],
    },
    {
        "name": "血脂异常",
        "category": "代谢内分泌",
        "tcm": ["痰湿内蕴", "痰湿", "脾虚湿盛"],
        "names": ["高血脂", "血脂高", "高脂血症", "血脂异常", "胆固醇高"],
        "ingredients": ["山楂", "燕麦", "黑木耳", "海带", "决明子", "薏米", "核桃",
                        "黑芝麻", "洋葱", "芹菜", "苦荞", "绞股蓝"],
        "keywords": ["降脂", "消脂", "化浊"],
        "advice": "减少动物脂肪与油炸食品，多吃膳食纤维，控制体重，戒烟限酒。",
        "taboo": ["血脂显著升高者需在医生指导下用药。"],
    },
    {
        "name": "冠心病/心梗预防",
        "category": "心脑血管",
        "tcm": ["血瘀", "气虚血瘀", "胸痹"],
        "names": ["冠心病", "心肌梗塞", "心肌梗死", "心梗", "心绞痛"],
        "ingredients": ["山楂", "黑木耳", "丹参", "三七", "海带", "核桃", "洋葱",
                        "大蒜", "红花", "桃仁"],
        "keywords": ["活血", "化瘀", "护心", "强心"],
        "advice": "低盐低脂、戒烟限酒、控制血压血脂，避免过劳与情绪激动。",
        "taboo": ["有明确冠心病者随身备药，胸痛胸闷立即就医。"],
    },
    {
        "name": "慢阻肺/呼吸道",
        "category": "呼吸系统",
        "tcm": ["肺虚", "肺燥", "阴虚", "脾虚"],
        "names": ["慢阻肺", "慢性阻塞性肺", "慢性支气管炎", "哮喘", "肺气肿"],
        "ingredients": ["百合", "银耳", "罗汉果", "川贝", "杏仁", "梨", "山药",
                        "黄芪", "麦冬", "沙参", "玉竹", "枇杷叶"],
        "keywords": ["润肺", "止咳", "平喘", "化痰"],
        "advice": "戒烟防尘，注意保暖防感冒，雾霾天减少外出，常做呼吸锻炼。",
        "taboo": ["急性发作或感染发热时应及时就医。"],
    },
    {
        "name": "骨质疏松/强骨",
        "category": "骨骼关节",
        "tcm": ["肾虚", "肝肾不足", "肾精不足"],
        "names": ["骨质疏松", "骨量减少", "骨质流失"],
        "ingredients": ["黑芝麻", "核桃", "枸杞", "虾皮", "海带", "山药", "黑豆",
                        "牛奶", "桑葚", "杜仲"],
        "keywords": ["补肾", "强骨", "壮骨", "补钙"],
        "advice": "充足钙与维生素D摄入，多晒太阳，负重运动，防跌倒。",
        "taboo": ["已确诊骨质疏松者应在医生指导下规范治疗。"],
    },
    {
        "name": "失眠/安神",
        "category": "神经精神",
        "tcm": ["心脾两虚", "心神不宁", "阴虚火旺", "肝郁", "心血不足"],
        "names": ["失眠", "睡眠障碍", "夜不能寐", "睡眠不好", "多梦易醒"],
        "ingredients": ["酸枣仁", "百合", "莲子", "桂圆", "红枣", "桑葚", "浮小麦",
                        "合欢皮", "夜交藤", "五味子", "龙眼肉"],
        "keywords": ["安神", "助眠", "养心", "宁心"],
        "advice": "睡前放松、规律作息、减少咖啡因，避免熬夜，营造安静睡眠环境。",
        "taboo": ["长期严重失眠建议就医，排查抑郁/焦虑等病因。"],
    },
    {
        "name": "便秘/润肠",
        "category": "消化系统",
        "tcm": ["津亏", "肠燥", "气虚", "血虚"],
        "names": ["便秘", "大便干结", "排便困难", "大便干燥"],
        "ingredients": ["决明子", "黑芝麻", "核桃", "燕麦", "蜂蜜", "火麻仁", "香蕉",
                        "杏仁", "桑葚", "黑木耳"],
        "keywords": ["润肠", "通便", "润燥"],
        "advice": "多吃蔬果与粗粮，充足饮水，定时排便，适度活动腹部。",
        "taboo": ["长期顽固性便秘或便血应就医排查器质性疾病。"],
    },
    {
        "name": "脾胃虚弱/消化",
        "category": "消化系统",
        "tcm": ["脾胃虚弱", "脾虚", "湿盛", "中气不足"],
        "names": ["消化不良", "慢性胃炎", "胃溃疡", "食欲不振", "胃胀", "腹胀"],
        "ingredients": ["山药", "薏米", "茯苓", "莲子", "红枣", "陈皮", "大枣",
                        "白术", "白扁豆", "小米"],
        "keywords": ["健脾", "益胃", "消食", "开胃"],
        "advice": "三餐规律、细嚼慢咽，少食生冷油腻，适度运动助运化。",
        "taboo": ["急性胃肠炎、消化道出血时禁食滋补之品，及时就医。"],
    },
    {
        "name": "气血不足/贫血",
        "category": "血液系统",
        "tcm": ["气血两虚", "血虚", "气虚", "心血不足"],
        "names": ["贫血", "缺铁性贫血", "气血不足", "低血压"],
        "ingredients": ["红枣", "枸杞", "当归", "黄芪", "桂圆", "桑葚", "黑芝麻",
                        "阿胶", "花生衣", "龙眼肉"],
        "keywords": ["补血", "养血", "补气", "益气"],
        "advice": "均衡营养，补充含铁食物，规律作息，避免过度劳累。",
        "taboo": ["确诊贫血者应查明病因（缺铁/巨幼/溶血等）后对因治疗。"],
    },
    {
        "name": "免疫力/易感冒",
        "category": "免疫调节",
        "tcm": ["卫气不固", "气虚", "正虚"],
        "names": ["免疫力低下", "易感冒", "反复感冒", "抵抗力差"],
        "ingredients": ["黄芪", "枸杞", "山药", "香菇", "大蒜", "红枣", "灵芝",
                        "刺五加", "人参"],
        "keywords": ["固表", "增强免疫", "扶正", "益气固表"],
        "advice": "均衡饮食、充足睡眠、规律运动，保持良好心态，注意保暖。",
        "taboo": ["反复感染或久病体虚应就医排查基础疾病。"],
    },
    {
        "name": "痛风/高尿酸",
        "category": "代谢内分泌",
        "tcm": ["湿热", "痰湿", "湿热下注"],
        "names": ["痛风", "高尿酸", "尿酸高", "尿酸偏高"],
        "ingredients": ["薏米", "赤小豆", "冬瓜", "玉米须", "芹菜", "黄瓜", "土茯苓",
                        "车前草", "菊苣"],
        "keywords": ["利湿", "排浊", "祛湿"],
        "advice": "限制高嘌呤食物（动物内脏/海鲜/浓汤），多饮水促尿酸排泄，控酒。",
        "taboo": ["急性痛风发作期应就医，避免自行服用止痛药掩盖病情。"],
    },
    {
        "name": "老年眼病/明目",
        "category": "感官",
        "tcm": ["肝肾不足", "肝血虚", "肝火上炎"],
        "names": ["老花眼", "白内障", "青光眼", "视力模糊", "视物不清", "眼干涩"],
        "ingredients": ["枸杞", "菊花", "决明子", "桑葚", "黑芝麻", "胡萝卜",
                        "蓝莓", "女贞子", "菟丝子"],
        "keywords": ["明目", "清肝明目", "养肝", "益精"],
        "advice": "控制用眼时长，多眺望休息，补充维生素A，定期眼科检查。",
        "taboo": ["突发视力下降、眼前黑影应尽快就医（排查视网膜病变等）。"],
    },
    {
        "name": "更年期/潮热",
        "category": "内分泌调节",
        "tcm": ["阴虚", "肾阴阳两虚", "肝郁", "心肾不交"],
        "names": ["更年期", "潮热", "烘热", "围绝经期"],
        "ingredients": ["百合", "麦冬", "莲子", "酸枣仁", "浮小麦", "桑葚", "枸杞",
                        "玫瑰花", "黑芝麻", "玉竹"],
        "keywords": ["滋阴", "调经", "疏肝"],
        "advice": "规律作息、适度运动、保持情绪稳定，适当补钙预防骨质疏松。",
        "taboo": ["更年期症状严重影响生活时可在医生指导下调理。"],
    },
    {
        "name": "健脑益智",
        "category": "神经精神",
        "tcm": ["肾精不足", "髓海不足", "肝肾不足"],
        "names": ["健忘", "记忆力下降", "老年痴呆", "阿尔茨海默", "须发早白"],
        "ingredients": ["核桃", "黑芝麻", "枸杞", "桂圆", "桑葚", "山药", "莲子",
                        "何首乌", "黑豆"],
        "keywords": ["健脑", "益智", "乌发", "益精"],
        "advice": "多动脑（阅读/下棋），地中海饮食，充足睡眠，社交活动。",
        "taboo": ["认知明显下降或性格突变应尽早就医评估。"],
    },
]

DISEASE_GROUPS = [d["name"] for d in GERIATRIC_DISEASES]


# ==================== 匹配与富化函数 ====================

def match_geriatric(item: Dict[str, Any], allow_ingredient_trigger: bool = False) -> List[Dict[str, Any]]:
    """对任意语料条目做老年病关联匹配。

    匹配维度：
    1. 现代病名：suitable_for / efficacy / name 文本直接出现疾病名/别名 —— 强信号
    2. 中医证型：suitable_for / efficacy / name 文本命中疾病 tcm 关键词 —— 强信号
    3. 功效词：efficacy / name 命中疾病 keywords —— 强信号
    4. 食材：ingredients / name 命中疾病 ingredients —— 佐证信号；
       默认仅作已触发疾病的补充理由；allow_ingredient_trigger=True 时（如商品
       自动兜底）可单独触发。

    返回：[{"disease": 病名, "category": 大类, "reasons": [命中原因]}]
    """
    suitable = " ".join(item.get("suitable_for", []) or [])
    efficacy = item.get("efficacy", "") or ""
    name = item.get("name", "") or ""
    ingredients = " ".join(item.get("ingredients", []) or [])
    text = f"{suitable} {efficacy} {name}"
    ing_text = f"{ingredients} {name}"

    hits: List[Dict[str, Any]] = []
    for d in GERIATRIC_DISEASES:
        reasons: List[str] = []
        triggered = False
        for n in d.get("names", []):
            if n and n in text:
                reasons.append(f"对应{n}")
                triggered = True
        for s in d["tcm"]:
            if s and s in text:
                reasons.append(f"{s}证型调理")
                triggered = True
        for k in d["keywords"]:
            if k and k in text:
                reasons.append(f"含{k}功效")
                triggered = True
        for ing in d["ingredients"]:
            if ing and ing in ing_text:
                if allow_ingredient_trigger:
                    triggered = True
                reasons.append(f"含{ing}食材")
        if triggered and reasons:
            hits.append({
                "disease": d["name"],
                "category": d["category"],
                "advice": d["advice"],
                "reasons": reasons[:3],
            })
    return hits


def enrich_geriatric(item: Dict[str, Any]) -> Dict[str, Any]:
    """在语料条目上附加老年病关联信息（就地修改并返回）。"""
    matched = match_geriatric(item)
    item["geriatric_diseases"] = [m["disease"] for m in matched]
    item["geriatric"] = matched
    return item


def is_geriatric_relevant(item: Dict[str, Any]) -> bool:
    """是否关联到至少一种老年病。"""
    return bool(item.get("geriatric_diseases"))


# ==================== 商城健康功效分类 ====================
# 主分类（中医辩证/常见老年病） → 对应疾病组名
# 商品手工映射保证准确（16种食材 + 套装）
PRODUCT_HEALTH: Dict[str, Dict[str, Any]] = {
    "宁夏枸杞": {"cats": ["糖尿病", "高血压", "骨质疏松/强骨", "老年眼病/明目", "免疫力/易感冒"],
                "primary": "老年眼病/明目"},
    "新疆红枣": {"cats": ["气血不足/贫血", "脾胃虚弱/消化", "失眠/安神", "免疫力/易感冒"],
                "primary": "气血不足/贫血"},
    "铁棍山药": {"cats": ["糖尿病", "脾胃虚弱/消化", "免疫力/易感冒", "骨质疏松/强骨"],
                "primary": "脾胃虚弱/消化"},
    "东北黑木耳": {"cats": ["高血压", "血脂异常", "冠心病/心梗预防", "便秘/润肠"],
                 "primary": "血脂异常"},
    "即食燕麦片": {"cats": ["糖尿病", "高血压", "血脂异常", "便秘/润肠"],
                 "primary": "血脂异常"},
    "熟黑芝麻": {"cats": ["便秘/润肠", "骨质疏松/强骨", "气血不足/贫血", "老年眼病/明目", "健脑益智"],
               "primary": "便秘/润肠"},
    "云南核桃": {"cats": ["健脑益智", "冠心病/心梗预防", "骨质疏松/强骨", "便秘/润肠"],
               "primary": "健脑益智"},
    "海带干": {"cats": ["高血压", "血脂异常", "痛风/高尿酸", "便秘/润肠"],
             "primary": "高血压"},
    "宁夏决明子": {"cats": ["高血压", "血脂异常", "便秘/润肠", "老年眼病/明目"],
                 "primary": "老年眼病/明目"},
    "金银花": {"cats": ["痛风/高尿酸", "慢阻肺/呼吸道", "免疫力/易感冒"],
             "primary": "免疫力/易感冒"},
    "玫瑰花茶": {"cats": ["更年期/潮热", "失眠/安神", "气血不足/贫血"],
               "primary": "更年期/潮热"},
    "莲子": {"cats": ["失眠/安神", "脾胃虚弱/消化", "更年期/潮热"],
           "primary": "失眠/安神"},
    "百合干": {"cats": ["慢阻肺/呼吸道", "失眠/安神", "更年期/潮热"],
             "primary": "慢阻肺/呼吸道"},
    "薏米": {"cats": ["糖尿病", "血脂异常", "痛风/高尿酸", "脾胃虚弱/消化"],
           "primary": "痛风/高尿酸"},
    "当归": {"cats": ["气血不足/贫血", "冠心病/心梗预防", "更年期/潮热"],
           "primary": "气血不足/贫血"},
    "黄芪": {"cats": ["免疫力/易感冒", "气血不足/贫血", "慢阻肺/呼吸道"],
           "primary": "免疫力/易感冒"},
}


def product_health_cats(product_name: str, description: str = "") -> Dict[str, Any]:
    """返回商品的健康功效分类（主分类+全部分类）。

    优先使用手工映射；未命中时退化为按名称/描述关键词自动匹配。
    """
    mapping = PRODUCT_HEALTH.get(product_name)
    if mapping:
        return {"health_cats": mapping["cats"], "health_primary": mapping["primary"]}
    # 自动匹配兜底（允许食材触发，商品没有 suitable_for/efficacy 文本）
    probe = {"name": product_name, "efficacy": description or "", "suitable_for": []}
    matched = match_geriatric(probe, allow_ingredient_trigger=True)
    cats = [m["disease"] for m in matched]
    return {"health_cats": cats, "health_primary": cats[0] if cats else "其他"}


def bundle_health_cats(bundle_name: str, description: str, item_names: List[str]) -> Dict[str, Any]:
    """返回套装的健康功效分类（按描述强匹配为主分类 + 组成食材并集）。"""
    cats: List[str] = []
    # 组成食材并集
    for ing in item_names:
        m = product_health_cats(ing)
        for c in m["health_cats"]:
            if c not in cats:
                cats.append(c)
    # 描述强匹配（中医证型/功效词）→ 决定主分类
    probe = {"name": bundle_name, "efficacy": description or "", "suitable_for": []}
    desc_hits = [m["disease"] for m in match_geriatric(probe)]
    for d in desc_hits:
        if d not in cats:
            cats.insert(0, d)
    primary = desc_hits[0] if desc_hits else (cats[0] if cats else "其他")
    return {"health_cats": cats, "health_primary": primary}
