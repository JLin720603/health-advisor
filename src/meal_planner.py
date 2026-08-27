#!/usr/bin/env python3
"""餐食规划模块 - 基于Profile和季节的一日三餐推荐

核心设计：
1. 每道食疗有明确的餐次适配标签（早餐/午餐/晚餐/加餐）
2. 主要食材与可购买产品关联
3. 基于季节、体质、年龄加权排序
4. 基于日期的确定性轮换，实现一周不重样
"""

import hashlib
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.protein import has_quality_protein, protein_source_of, protein_summary


# ==================== 食谱元数据 ====================
# 为每道食疗定义：餐次、主要食材、季节适配、体质适配、制作难度
RECIPE_META = {
    "dt_001": {  # 四神汤
        "name": "四神汤",
        "dish_type": "炖汤",
        "meal_types": ["lunch", "dinner"],
        "main_ingredients": ["山药", "莲子", "茯苓", "芡实"],
        "pairing": "建议搭配：米饭 + 清炒时蔬（如西兰花、菜心）",
        "season_tags": ["春季", "夏季", "长夏"],
        "constitution_tags": ["气虚质", "痰湿质"],
        "difficulty": "medium",
        "tags": ["健脾祛湿", "养心安神"],
    },
    "dt_002": {  # 银耳莲子羹
        "name": "银耳莲子羹",
        "dish_type": "甜羹",
        "meal_types": ["breakfast", "tea"],
        "main_ingredients": ["莲子", "红枣"],
        "pairing": "建议搭配：全麦面包或馒头 + 水煮蛋",
        "season_tags": ["秋季", "冬季"],
        "constitution_tags": ["阴虚质", "气郁质"],
        "difficulty": "easy",
        "tags": ["滋阴润肺", "养心安神"],
    },
    "dt_003": {  # 当归生姜羊肉汤
        "name": "当归生姜羊肉汤",
        "dish_type": "炖汤",
        "meal_types": ["lunch", "dinner"],
        "main_ingredients": ["当归", "生姜"],
        "pairing": "建议搭配：米饭 + 白萝卜或胡萝卜炒菜",
        "season_tags": ["冬季"],
        "constitution_tags": ["阳虚质", "血瘀质"],
        "difficulty": "hard",
        "tags": ["温阳散寒", "补血调经"],
    },
    "dt_004": {  # 红豆薏米粥
        "name": "红豆薏米粥",
        "dish_type": "粥品",
        "meal_types": ["breakfast"],
        "main_ingredients": ["薏米"],
        "pairing": "建议搭配：凉拌黄瓜或酱菜 + 水煮蛋",
        "season_tags": ["夏季", "长夏"],
        "constitution_tags": ["痰湿质", "湿热质"],
        "difficulty": "easy",
        "tags": ["健脾利湿", "消肿解毒"],
    },
    "dt_005": {  # 黄芪枸杞乌鸡汤
        "name": "黄芪枸杞乌鸡汤",
        "dish_type": "炖汤",
        "meal_types": ["lunch", "dinner"],
        "main_ingredients": ["黄芪", "红枣"],
        "pairing": "建议搭配：米饭 + 清蒸鱼或蒜蓉西兰花",
        "season_tags": ["秋季", "冬季"],
        "constitution_tags": ["气虚质"],
        "difficulty": "hard",
        "tags": ["补气养血", "滋补肝肾"],
    },
    "dt_006": {  # 百合雪梨汤
        "name": "百合雪梨汤",
        "dish_type": "甜汤",
        "meal_types": ["breakfast", "tea"],
        "main_ingredients": ["百合干"],
        "pairing": "建议搭配：小米粥或燕麦粥 + 蒸南瓜",
        "season_tags": ["秋季"],
        "constitution_tags": ["阴虚质"],
        "difficulty": "easy",
        "tags": ["润肺止咳", "清热化痰"],
    },
    "dt_007": {  # 山药排骨汤
        "name": "山药排骨汤",
        "dish_type": "炖汤",
        "meal_types": ["lunch", "dinner"],
        "main_ingredients": ["山药"],
        "pairing": "建议搭配：米饭 + 清炒菠菜或蒜蓉生菜",
        "season_tags": ["春季", "秋季", "冬季"],
        "constitution_tags": ["气虚质", "阴虚质"],
        "difficulty": "medium",
        "tags": ["健脾益胃", "滋肾益精"],
    },
    "dt_008": {  # 酸枣仁粥
        "name": "酸枣仁粥",
        "dish_type": "粥品",
        "meal_types": ["breakfast"],
        "main_ingredients": [],
        "pairing": "建议搭配：凉拌木耳或清蒸豆腐 + 少量面食",
        "season_tags": ["春季", "夏季", "秋季", "冬季"],
        "constitution_tags": ["气郁质", "阴虚质"],
        "difficulty": "easy",
        "tags": ["养心安神", "敛汗生津"],
    },
    "dt_009": {  # 冬瓜海带汤
        "name": "冬瓜海带汤",
        "dish_type": "清汤",
        "meal_types": ["lunch", "dinner"],
        "main_ingredients": ["海带"],
        "pairing": "建议搭配：杂粮饭 + 番茄炒蛋或清炒豆角",
        "season_tags": ["夏季"],
        "constitution_tags": ["湿热质", "痰湿质"],
        "difficulty": "easy",
        "tags": ["清热利水", "消肿降脂"],
    },
    "dt_010": {  # 黑芝麻核桃糊
        "name": "黑芝麻核桃糊",
        "dish_type": "糊品",
        "meal_types": ["breakfast", "tea"],
        "main_ingredients": ["熟黑芝麻", "核桃"],
        "pairing": "建议搭配：全麦面包 + 牛奶或豆浆",
        "season_tags": ["秋季", "冬季"],
        "constitution_tags": ["气虚质", "肾虚"],
        "difficulty": "easy",
        "tags": ["补肝肾", "益精血", "健脑乌发"],
    },
    "dt_011": {  # 陈皮普洱茶
        "name": "陈皮普洱茶",
        "dish_type": "茶饮",
        "meal_types": ["tea"],
        "main_ingredients": [],
        "pairing": "餐后半小时饮用，帮助消化，无需搭配食物",
        "season_tags": ["春季", "夏季", "秋季", "冬季"],
        "constitution_tags": ["痰湿质", "气郁质"],
        "difficulty": "easy",
        "tags": ["理气健脾", "消食化滞"],
    },
    "dt_012": {  # 玫瑰花茶
        "name": "玫瑰花茶",
        "dish_type": "茶饮",
        "meal_types": ["tea"],
        "main_ingredients": ["玫瑰花茶", "红枣"],
        "pairing": "上午或下午茶时间饮用，可搭配少量坚果",
        "season_tags": ["春季"],
        "constitution_tags": ["气郁质", "血瘀质"],
        "difficulty": "easy",
        "tags": ["疏肝理气", "活血调经"],
    },
}

# 年龄段饮食倾向
AGE_PREFERENCES = {
    "child": {"breakfast": ["easy"], "lunch": ["easy", "medium"], "dinner": ["easy"]},
    "teen": {"breakfast": ["easy", "medium"], "lunch": ["medium"], "dinner": ["easy", "medium"]},
    "young": {"breakfast": ["easy", "medium"], "lunch": ["medium", "hard"], "dinner": ["medium"]},
    "middle": {"breakfast": ["easy"], "lunch": ["medium"], "dinner": ["easy", "medium"]},
    "senior": {"breakfast": ["easy"], "lunch": ["easy", "medium"], "dinner": ["easy"]},
}

# 性别饮食倾向（中医理论）
GENDER_PREFERENCES = {
    "male": {"prefer": ["补气", "补肾", "健脾"], "avoid": []},
    "female": {"prefer": ["养血", "疏肝", "调经"], "avoid": []},
}

# 餐次名称
MEAL_NAMES = {
    "breakfast": "🌅 早餐",
    "lunch": "☀️ 午餐",
    "dinner": "🌙 晚餐",
    "tea": "🍵 茶饮",
}


def _get_season(dt: Optional[datetime] = None) -> str:
    """根据日期判断季节"""
    month = (dt or datetime.now()).month
    if month in (3, 4, 5):
        return "春季"
    if month in (6, 7, 8):
        return "夏季"
    if month in (9, 10, 11):
        return "秋季"
    return "冬季"


def _get_age_group(age: Optional[int]) -> str:
    """根据年龄判断年龄段"""
    if age is None:
        return "young"
    if age <= 12:
        return "child"
    if age <= 18:
        return "teen"
    if age <= 35:
        return "young"
    if age <= 55:
        return "middle"
    return "senior"


def _day_seed(date_str: str) -> int:
    """基于日期生成确定性种子，用于轮换"""
    h = hashlib.md5(date_str.encode()).hexdigest()
    return int(h[:8], 16)


def _score_recipe(
    recipe_id: str,
    meta: dict,
    season: str,
    constitution: str,
    age_group: str,
    gender: str,
) -> float:
    """为食谱打分（越高越推荐）"""
    score = 0.0

    # 季节匹配（+3分，不匹配-2分，四季皆宜不减分）
    is_all_season = len(meta["season_tags"]) >= 4
    if season in meta["season_tags"]:
        score += 3
    elif not is_all_season:
        score -= 2

    # 体质匹配（+4分）
    if constitution and constitution in meta["constitution_tags"]:
        score += 4

    # 年龄难度适配（+2分）
    age_pref = AGE_PREFERENCES.get(age_group, {})
    if meta["difficulty"] in age_pref.get("breakfast", []) + age_pref.get("lunch", []) + age_pref.get("dinner", []):
        score += 2

    # 性别倾向（+1分）
    gender_pref = GENDER_PREFERENCES.get(gender, {})
    if any(kw in "".join(meta["tags"]) for kw in gender_pref.get("prefer", [])):
        score += 1

    return score


def _select_meal_recipes(
    pool: List[tuple],
    count: int,
    day_seed: int,
    used_ids: set,
) -> List[str]:
    """从候选池中选择食谱，优先高分，用日期种子实现轮换"""
    # 按分数降序，同分数用日期种子打乱
    sorted_pool = sorted(pool, key=lambda x: (-x[1], _day_seed(f"{x[0]}_{day_seed}")))
    selected = []
    for rid, _ in sorted_pool:
        if rid not in used_ids:
            selected.append(rid)
            used_ids.add(rid)
            if len(selected) >= count:
                break
    # 如果不够，允许重复但选择不同的
    if len(selected) < count:
        for rid, _ in sorted_pool:
            if rid not in selected:
                selected.append(rid)
                if len(selected) >= count:
                    break
    return selected


def generate_daily_menu(
    recipe_data: List[dict],
    season: Optional[str] = None,
    constitution: str = "",
    age: Optional[int] = None,
    gender: str = "",
    target_date: Optional[datetime] = None,
) -> Dict[str, Any]:
    """生成一日三餐推荐

    Args:
        recipe_data: 食疗语料数据（含id/name/ingredients/method/efficacy等）
        season: 季节，不传则自动判断
        constitution: 体质类型
        age: 年龄
        gender: 性别
        target_date: 目标日期，不传则今天

    Returns:
        结构化的一日三餐数据
    """
    dt = target_date or datetime.now()
    season = season or _get_season(dt)
    age_group = _get_age_group(age)
    seed = _day_seed(dt.strftime("%Y-%m-%d"))

    # 构建食谱ID到完整数据的映射
    recipe_map = {r["id"]: r for r in recipe_data if r.get("id") in RECIPE_META}

    # 按餐次分类并打分
    meal_pools = {"breakfast": [], "lunch": [], "dinner": [], "tea": []}
    for rid, meta in RECIPE_META.items():
        if rid not in recipe_map:
            continue
        score = _score_recipe(rid, meta, season, constitution, age_group, gender)
        for meal in meta["meal_types"]:
            meal_pools[meal].append((rid, score))

    # 选择三餐（优先不重复）
    used_ids = set()
    breakfast = _select_meal_recipes(meal_pools["breakfast"], 1, seed, used_ids)
    lunch = _select_meal_recipes(meal_pools["lunch"], 1, seed + 1, used_ids)
    dinner = _select_meal_recipes(meal_pools["dinner"], 1, seed + 2, used_ids)
    tea = _select_meal_recipes(meal_pools["tea"], 1, seed + 3, used_ids)

    # 组装结果
    def _build_meal(rid_list, meal_type):
        if not rid_list:
            return None
        rid = rid_list[0]
        recipe = recipe_map[rid]
        meta = RECIPE_META[rid]
        return {
            "id": rid,
            "name": recipe.get("name", meta["name"]),
            "dish_type": meta.get("dish_type", ""),
            "pairing": meta.get("pairing", ""),
            "meal_type": meal_type,
            "meal_name": MEAL_NAMES.get(meal_type, meal_type),
            "ingredients": recipe.get("ingredients", []),
            "main_ingredients": meta["main_ingredients"],
            "method": recipe.get("method", ""),
            "efficacy": recipe.get("efficacy", ""),
            "suitable_for": recipe.get("suitable_for", []),
            "taboo": recipe.get("taboo", []),
            "tags": meta["tags"],
            "difficulty": meta["difficulty"],
            "has_protein": has_quality_protein(recipe),
            "protein_source": protein_source_of(recipe.get("ingredients", [])),
        }

    result = {
        "date": dt.strftime("%Y-%m-%d"),
        "weekday": ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][dt.weekday()],
        "season": season,
        "constitution": constitution,
        "age": age,
        "age_group": age_group,
        "gender": gender,
        "meals": {
            "breakfast": _build_meal(breakfast, "breakfast"),
            "lunch": _build_meal(lunch, "lunch"),
            "dinner": _build_meal(dinner, "dinner"),
            "tea": _build_meal(tea, "tea"),
        },
    }

    # 提取今日所有主要食材（去重，并标注用于哪道菜）
    all_ingredients = []
    seen = set()
    for meal in result["meals"].values():
        if meal:
            for ing in meal["main_ingredients"]:
                if ing not in seen:
                    all_ingredients.append({
                        "name": ing,
                        "used_in": meal["name"],
                        "meal_type": meal["meal_type"],
                        "meal_name": meal["meal_name"],
                    })
                    seen.add(ing)
    result["today_ingredients"] = all_ingredients

    return result


def generate_week_menu(
    recipe_data: List[dict],
    season: Optional[str] = None,
    constitution: str = "",
    age: Optional[int] = None,
    gender: str = "",
) -> List[Dict[str, Any]]:
    """生成未来7天的食谱预览（确保每日菜单不重样）

    策略：预计算当前季节所有有效的三餐组合，按综合评分排序，
    选取前7个不重复的组合分配给7天。
    """
    from datetime import timedelta
    from itertools import product

    today = datetime.now()
    current_season = season or _get_season(today)
    age_group = _get_age_group(age)

    # 构建食谱ID到完整数据的映射
    recipe_map = {r["id"]: r for r in recipe_data if r.get("id") in RECIPE_META}

    # 按餐次分类并打分
    meal_pools = {"breakfast": [], "lunch": [], "dinner": [], "tea": []}
    for rid, meta in RECIPE_META.items():
        if rid not in recipe_map:
            continue
        score = _score_recipe(rid, meta, current_season, constitution, age_group, gender)
        for meal in meta["meal_types"]:
            meal_pools[meal].append((rid, score))

    # 按分数降序排列每个餐次的候选
    for meal in meal_pools:
        meal_pools[meal].sort(key=lambda x: -x[1])

    # 预计算所有有效的三餐组合（早+午+晚，午晚不重复）
    breakfast_ids = [rid for rid, _ in meal_pools["breakfast"]]
    lunch_ids = [rid for rid, _ in meal_pools["lunch"]]
    dinner_ids = [rid for rid, _ in meal_pools["dinner"]]
    tea_ids = [rid for rid, _ in meal_pools["tea"]]

    # 生成所有有效组合并计算综合分
    combos = []
    for b, l, d in product(breakfast_ids, lunch_ids, dinner_ids):
        if b == l or b == d or l == d:  # 三餐不能有重复
            continue
        # 综合分 = 三餐分数之和
        score_map = {rid: s for rid, s in meal_pools["breakfast"] + meal_pools["lunch"] + meal_pools["dinner"]}
        total = score_map.get(b, 0) + score_map.get(l, 0) + score_map.get(d, 0)
        combos.append((total, b, l, d))

    # 按综合分降序，取前7个不重复
    combos.sort(key=lambda x: -x[0])
    selected_combos = []
    seen = set()
    for total, b, l, d in combos:
        key = (b, l, d)
        if key not in seen:
            seen.add(key)
            selected_combos.append((b, l, d))
            if len(selected_combos) >= 7:
                break

    # 如果组合不足7个（极端情况），允许重复补充
    while len(selected_combos) < 7 and combos:
        for total, b, l, d in combos:
            selected_combos.append((b, l, d))
            if len(selected_combos) >= 7:
                break

    # 为每天分配组合并生成完整菜单
    week = []
    for i in range(7):
        dt = today + timedelta(days=i)
        day_season = _get_season(dt)

        # 跨季节的日子单独生成菜单
        if day_season != current_season:
            day_menu = generate_daily_menu(recipe_data, day_season, constitution, age, gender, dt)
            week.append(day_menu)
            continue

        b_id, l_id, d_id = selected_combos[i] if i < len(selected_combos) else selected_combos[-1]

        # 选择加餐（优先当季高分且不与三餐重复）
        used = {b_id, l_id, d_id}
        s_id = None
        for rid, _ in meal_pools["tea"]:
            if rid not in used:
                s_id = rid
                break
        if not s_id and tea_ids:
            s_id = tea_ids[0]

        def _build(rid, meal_type):
            if not rid or rid not in recipe_map:
                return None
            recipe = recipe_map[rid]
            meta = RECIPE_META[rid]
            return {
                "id": rid,
                "name": recipe.get("name", meta["name"]),
                "dish_type": meta.get("dish_type", ""),
                "pairing": meta.get("pairing", ""),
                "meal_type": meal_type,
                "meal_name": MEAL_NAMES.get(meal_type, meal_type),
                "ingredients": recipe.get("ingredients", []),
                "main_ingredients": meta["main_ingredients"],
                "method": recipe.get("method", ""),
                "efficacy": recipe.get("efficacy", ""),
                "suitable_for": recipe.get("suitable_for", []),
                "taboo": recipe.get("taboo", []),
                "tags": meta["tags"],
                "difficulty": meta["difficulty"],
                "has_protein": has_quality_protein(recipe),
                "protein_source": protein_source_of(recipe.get("ingredients", [])),
            }

        # 提取当日主要食材
        all_ingredients = []
        seen_ing = set()
        for meal in [_build(b_id, "breakfast"), _build(l_id, "lunch"), _build(d_id, "dinner")]:
            if meal:
                for ing in meal["main_ingredients"]:
                    if ing not in seen_ing:
                        all_ingredients.append(ing)
                        seen_ing.add(ing)

        week.append({
            "date": dt.strftime("%Y-%m-%d"),
            "weekday": ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][dt.weekday()],
            "season": day_season,
            "meals": {
                "breakfast": _build(b_id, "breakfast"),
                "lunch": _build(l_id, "lunch"),
                "dinner": _build(d_id, "dinner"),
                "tea": _build(s_id, "tea"),
            },
            "today_ingredients": all_ingredients,
        })

    return week


def match_ingredients_to_products(
    ingredients: List[str],
    products: List[dict],
) -> List[Dict[str, Any]]:
    """将食材名称匹配到可购买的产品

    匹配规则：食材名包含产品名或产品名包含食材名
    """
    matched = []
    for ing in ingredients:
        best_match = None
        for p in products:
            pname = p.get("name", "")
            # 精确匹配或包含匹配
            if ing == pname or ing in pname or pname in ing:
                best_match = p
                break
            # 模糊匹配（去掉"干""熟""片"等后缀）
            ing_clean = ing.replace("干", "").replace("熟", "").replace("片", "")
            if ing_clean and ing_clean in pname:
                best_match = p
                break
        if best_match:
            matched.append({
                "ingredient": ing,
                "product_id": best_match.get("id"),
                "product_name": best_match.get("name"),
                "price": best_match.get("price"),
                "category": best_match.get("category"),
            })
        else:
            matched.append({
                "ingredient": ing,
                "product_id": None,
                "product_name": None,
                "price": None,
                "category": None,
            })
    return matched


# ==================== 地区食谱库集成（v2.4新增） ====================
# 从1600道地区食谱库中按"地区+季节+餐次类型"挑选三餐，
# 大幅扩充推荐来源，保证地区时令特色与一周不重样。

# 餐次 → 允许的食谱类型
MEAL_TYPE_POOL = {
    "breakfast": ["粥品", "主食"],
    "lunch": ["炖汤", "菜式", "主食"],
    "dinner": ["炖汤", "菜式", "主食"],
    "tea": ["茶饮", "甜品"],
}


def _regional_recipe_score(
    recipe: dict,
    season: str,
    constitution: str,
    age_group: str,
) -> float:
    """地区食谱打分：季节匹配优先，体质对症加分"""
    score = 0.0
    # 季节匹配（核心+5）
    if recipe.get("season") == season:
        score += 5
    # 对症/体质匹配（+3）
    suitable = recipe.get("suitable_for", [])
    if constitution and any(constitution in s or s in constitution for s in suitable):
        score += 3
    # 地区特色菜略加分（真实地方做法+1）
    if recipe.get("source") == "地区特色养生菜":
        score += 1
    # 老年人优质蛋白加分（+2）：清淡之外重点补充鱼/肉/蛋/豆（v2.7）
    if age_group == "senior" and has_quality_protein(recipe):
        score += 2
    return score


def _health_tea_score(tea: dict, season: str, constitution: str) -> float:
    """养生茶饮打分：时令匹配+5，体质/病症对症+5，地区特色+1"""
    score = 0.0
    if tea.get("season") == season:
        score += 5
    suitable = tea.get("suitable_for", [])
    tags = CONSTITUTION_TEA_TAGS.get(constitution, [])
    if tags and any(t in suitable for t in tags):
        score += 5
    if tea.get("source") == "药食同源养生茶" and tea.get("region"):
        score += 1
    return score


# 体质 → 关联养生茶标签（用于对症匹配）
CONSTITUTION_TEA_TAGS = {
    "气虚质": ["气虚", "脾虚"],
    "阳虚质": ["阳虚", "畏寒"],
    "阴虚质": ["阴虚", "咽干"],
    "痰湿质": ["痰湿", "湿气重"],
    "湿热质": ["湿热", "湿气重"],
    "血瘀质": ["血瘀"],
    "气郁质": ["气滞", "肝郁"],
    "平和质": [],
    "特禀质": ["易感冒"],
}


def _health_tea_matched(tea: dict, constitution: str) -> bool:
    """茶饮是否对症当前体质"""
    tags = CONSTITUTION_TEA_TAGS.get(constitution, [])
    if not tags:
        return False
    suitable = tea.get("suitable_for", [])
    return any(t in suitable for t in tags)


def generate_regional_daily_menu(
    regional_recipes: List[dict],
    region: str = "",
    season: Optional[str] = None,
    constitution: str = "",
    age: Optional[int] = None,
    gender: str = "",
    target_date: Optional[datetime] = None,
    health_teas: Optional[List[dict]] = None,
    used_tea_names: Optional[set] = None,
) -> Dict[str, Any]:
    """基于地区食谱库生成一日三餐（含地区特色+时令）

    Args:
        regional_recipes: 地区食谱语料（regional_recipes.json，含region/season/type）
        region: 用户所在地区（华北/东北/华东/华中/华南/西南/西北/港澳台）
        season: 当前季节
        constitution/age/gender: 用户Profile
        target_date: 目标日期
        health_teas: 养生茶饮语料（health_teas.json），当日茶饮优先从此库选取
        used_tea_names: 已用茶饮名集合（跨天传同一集合可实现一周茶饮不重样）

    Returns:
        与 generate_daily_menu 相同结构的一日三餐
    """
    dt = target_date or datetime.now()
    season = season or _get_season(dt)
    age_group = _get_age_group(age)
    seed = _day_seed(dt.strftime("%Y-%m-%d") + (region or "default"))

    # 筛选本地区+本季节的食谱池
    pool = [r for r in regional_recipes
            if r.get("region") == region and r.get("season") == season]

    # 如果地区库为空，回退到全部食谱按季节筛选
    if not pool:
        pool = [r for r in regional_recipes if r.get("season") == season]
    if not pool:
        pool = list(regional_recipes)

    recipe_map = {r["id"]: r for r in pool}

    # 按餐次类型分组并打分
    meal_pools = {"breakfast": [], "lunch": [], "dinner": [], "tea": []}
    for r in pool:
        dtype = r.get("type", "炖汤")
        score = _regional_recipe_score(r, season, constitution, age_group)
        for meal, allowed in MEAL_TYPE_POOL.items():
            if dtype in allowed:
                meal_pools[meal].append((r["id"], score))

    # 选择三餐（按菜名去重；分数加权+日期种子随机，高分更优但每日轮换）
    used_ids = set()
    used_names = set()
    if used_tea_names is None:
        used_tea_names = set()
    import random as _random

    def _pick(meal, offset, extra_names=None, require_protein=False):
        candidates = [(rid, sc) for rid, sc in meal_pools[meal]
                      if rid not in used_ids
                      and recipe_map.get(rid) and recipe_map[rid].get("name") not in used_names
                      and (not extra_names or recipe_map[rid].get("name") not in extra_names)]
        if not candidates:
            return []
        # 老年蛋白优先：候选收窄到含优质蛋白的菜（v2.7）
        if require_protein:
            protein_cands = [(rid, sc) for rid, sc in candidates
                             if has_quality_protein(recipe_map[rid])]
            if protein_cands:
                candidates = protein_cands
        rng = _random.Random(seed + offset)
        # 分数加权：score>=8权重×3，>=5权重×2，其余×1
        weights = [3 if sc >= 8 else (2 if sc >= 5 else 1) for _, sc in candidates]
        picked = rng.choices(candidates, weights=weights, k=1)[0]
        rid = picked[0]
        used_ids.add(rid)
        used_names.add(recipe_map[rid].get("name"))
        return [rid]

    # 老年人（>=60岁）：三餐均优先含优质蛋白，午餐/晚餐必含（v2.7）
    is_senior = age_group == "senior"
    breakfast = _pick("breakfast", 0, require_protein=is_senior)
    lunch = _pick("lunch", 1, require_protein=is_senior)
    dinner = _pick("dinner", 2, require_protein=is_senior)

    # 老年修复：若午餐/晚餐仍缺蛋白（极端情况），从该餐次未用的蛋白候选强制重选
    if is_senior:
        for mk, offset_off in (("lunch", 11), ("dinner", 12)):
            cur = lunch if mk == "lunch" else dinner
            if not cur:
                continue
            rid = cur[0]
            rec = recipe_map.get(rid)
            if rec and not has_quality_protein(rec):
                protein_cands = [r2 for r2, _ in meal_pools[mk]
                                 if r2 not in used_ids
                                 and recipe_map.get(r2)
                                 and recipe_map[r2].get("name") not in used_names
                                 and has_quality_protein(recipe_map[r2])]
                if protein_cands:
                    # 释放当前占用后重选
                    used_ids.discard(rid)
                    used_names.discard(rec.get("name"))
                    rng = _random.Random(seed + offset_off)
                    new_rid = rng.choice(protein_cands)
                    used_ids.add(new_rid)
                    used_names.add(recipe_map[new_rid].get("name"))
                    if mk == "lunch":
                        lunch = [new_rid]
                    else:
                        dinner = [new_rid]

    # 茶饮：优先从独立养生茶饮库选取（地区+时令匹配、体质对症、周内不重样）
    tea = []
    tea_pool = []
    tea_map = {}
    if health_teas:
        tea_pool = [t for t in health_teas
                    if t.get("region") == region and t.get("season") == season]
        if not tea_pool:
            tea_pool = [t for t in health_teas if t.get("season") == season]
        if tea_pool:
            tea_map = {t["id"]: t for t in tea_pool}
    if tea_pool:
        def _not_used(t):
            return t["name"] not in used_tea_names and t["name"] not in used_names
        # 对症茶优先（且周内未用）；若本周对症茶已用完，则退回其他未用茶饮
        matched_cands = [t for t in tea_pool if _health_tea_matched(t, constitution) and _not_used(t)]
        general_cands = [t for t in tea_pool if _not_used(t)]
        if matched_cands:
            candidates = matched_cands
        elif general_cands:
            candidates = general_cands
        else:
            # 整周池几乎用尽才放宽（仅排除当日已用）
            candidates = [t for t in tea_pool if t["name"] not in used_names]
        if candidates:
            rng = _random.Random(seed + 3)
            if matched_cands:
                # 对症茶内按日期种子轮换，保证每日不重样
                ordered = sorted(candidates, key=lambda t: rng.random())
                picked = ordered[0]
            else:
                weights = [8 if _health_tea_matched(t, constitution)
                           else (2 if _health_tea_score(t, season, constitution) >= 6 else 1)
                           for t in candidates]
                picked = rng.choices(candidates, weights=weights, k=1)[0]
            tea = [picked["id"]]
            # 注册到 recipe_map，供 _build_meal 组装
            recipe_map[picked["id"]] = picked
            used_tea_names.add(picked["name"])
            used_names.add(picked["name"])
    if not tea:
        tea = _pick("tea", 3, extra_names=used_tea_names)

    def _build_meal(rid_list, meal_type):
        if not rid_list:
            return None
        rid = rid_list[0]
        recipe = recipe_map.get(rid)
        if not recipe:
            return None
        return {
            "id": rid,
            "name": recipe.get("name", ""),
            "dish_type": recipe.get("type", ""),
            "pairing": _regional_pairing(recipe, meal_type),
            "meal_type": meal_type,
            "meal_name": MEAL_NAMES.get(meal_type, meal_type),
            "ingredients": recipe.get("ingredients", []),
            "main_ingredients": recipe.get("ingredients", [])[:3],
            "method": recipe.get("method", ""),
            "efficacy": recipe.get("efficacy", ""),
            "suitable_for": recipe.get("suitable_for", []),
            "taboo": recipe.get("taboo", []),
            "tags": recipe.get("suitable_for", [])[:2],
            "difficulty": "medium",
            "region": recipe.get("region", region),
            "source": recipe.get("source", ""),
            "has_protein": has_quality_protein(recipe),
            "protein_source": recipe.get("protein") or protein_source_of(recipe.get("ingredients", [])),
        }

    result = {
        "date": dt.strftime("%Y-%m-%d"),
        "weekday": ["周一", "周二", "周三", "周四", "周五", "周六", "周日"][dt.weekday()],
        "season": season,
        "region": region,
        "constitution": constitution,
        "age": age,
        "age_group": age_group,
        "gender": gender,
        "meals": {
            "breakfast": _build_meal(breakfast, "breakfast"),
            "lunch": _build_meal(lunch, "lunch"),
            "dinner": _build_meal(dinner, "dinner"),
            "tea": _build_meal(tea, "tea"),
        },
        "regional_recipe": True,
    }

    # 提取今日所有主要食材（标注用于哪道菜）
    all_ingredients = []
    seen = set()
    for meal in result["meals"].values():
        if meal:
            for ing in meal["main_ingredients"]:
                clean = ing.replace("适量", "").replace("克", "").replace("个", "").replace("颗", "").replace("片", "").replace("半只", "")
                key = clean[:3]
                if key and key not in seen:
                    all_ingredients.append({
                        "name": clean,
                        "used_in": meal["name"],
                        "meal_type": meal["meal_type"],
                        "meal_name": meal["meal_name"],
                    })
                    seen.add(key)
    result["today_ingredients"] = all_ingredients

    # 今日优质蛋白小结（v2.7）
    meal_list = [m for m in result["meals"].values() if m]
    protein_sources = protein_summary(meal_list)
    result["protein_sources"] = protein_sources
    result["protein_tip"] = ""
    if is_senior:
        srcs = "、".join(protein_sources) if protein_sources else "（今日未匹配到）"
        result["protein_tip"] = (
            f"老年人需每日补充优质蛋白：今日来源 — {srcs}。"
            "建议每餐保证一份鱼/肉/蛋/豆制品，清淡烹调（清蒸、炖、煮为佳）。"
        )
    elif protein_sources:
        result["protein_tip"] = f"今日优质蛋白来源：{'、'.join(protein_sources)}。"

    return result


def _regional_pairing(recipe: dict, meal_type: str) -> str:
    """根据餐次给出搭配建议"""
    dtype = recipe.get("type", "")
    name = recipe.get("name", "")
    if dtype == "炖汤":
        return f"建议搭配：米饭 + 清炒时蔬（如西兰花、菜心），{name}作主菜"
    if dtype == "粥品":
        return "建议搭配：水煮蛋或凉拌小菜，营养均衡"
    if dtype == "茶饮":
        return "建议作为餐后或下午茶饮，搭配少量点心"
    if dtype == "甜品":
        return "建议作为餐后甜点或下午茶，不宜过量"
    if dtype == "菜式":
        return f"建议搭配：米饭 + 时令蔬菜，{name}作主菜"
    if dtype == "主食":
        return "建议搭配：汤品或清炒时蔬，一菜一汤"
    return "建议按家常口味搭配主食与蔬菜"
