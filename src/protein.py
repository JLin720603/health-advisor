#!/usr/bin/env python3
"""优质蛋白质识别模块（老年饮食重点，v2.7 新增）

背景：老年人饮食除清淡外需重点补充优质蛋白质（鱼/虾/贝/禽/瘦肉/蛋/奶/豆制品）。
本模块为"优质蛋白"判定与蛋白来源提取提供唯一权威实现，供：
  1. meal_planner 老年用户的每日食谱蛋白优先与蛋白保证逻辑
  2. corpus/gen_protein_recipes.py 语料蛋白覆盖率核算
  3. 前端展示"优质蛋白"标签

关键词设计说明：
- 覆盖水产/畜禽/蛋奶豆五类；不用裸"鸡""鸭"（避免误命中 鸡头米/鸡蛋花/鸭血糯 等
  非蛋白食材）；裸"猪/牛/羊/鱼/贝"经语料核查无假阳性冲突。
"""

PROTEIN_KEYWORDS = [
    # 水产
    "鱼", "虾", "蟹", "贝", "蛤", "蚝", "牡蛎", "海参", "鲍鱼", "花胶", "鱿鱼", "章鱼",
    "鳝", "鳜", "鳊", "鲶", "鲈", "鲫", "鲤", "鲳", "带鱼", "银鱼", "石斑", "草鱼",
    "武昌", "甲鱼", "泥鳅", "干贝", "扇贝", "蛤蜊", "花蛤", "基围虾", "河虾", "虾仁",
    "三文鱼", "鳕鱼", "鱼片", "鱼头",
    # 畜禽
    "瘦肉", "肉末", "肉片", "肉馅", "排骨", "猪肝", "猪血", "猪肚", "猪骨", "牛腩", "羊排",
    "羊杂", "腊肉", "火腿", "香肠", "鸡胸", "鸡腿", "鸡块", "鸡丝", "鸡肉", "土鸡", "乌鸡",
    "老鸭", "鸭肉", "鸭腿", "鹅", "乳鸽", "兔肉", "牛肉", "羊肉", "猪肉", "猪", "牛", "羊",
    # 蛋奶豆
    "鸡蛋", "鸭蛋", "鹌鹑蛋", "蛋羹", "蛋花", "蛋液", "蛋清", "蒸蛋",
    "豆腐", "豆干", "豆皮", "腐竹", "豆花", "豆浆", "黄豆", "黑豆", "奶酪",
    "牛奶", "酸奶", "奶粉",
]

# 含"鸡/鸭/蛋"等字的非蛋白食材（误命中排除）
PROTEIN_EXCLUSIONS = ["鸡头米", "鸡蛋花", "鸭血糯"]


def _ingredients_text(recipe_or_ingredients):
    """统一提取待匹配文本：食谱 dict 或食材列表 → (ingredients列表, 附加name文本)"""
    if isinstance(recipe_or_ingredients, dict):
        ings = recipe_or_ingredients.get("ingredients", []) or []
        name = recipe_or_ingredients.get("name", "")
        return ings, name
    return recipe_or_ingredients or [], ""


def has_quality_protein(recipe_or_ingredients) -> bool:
    """判断一份食谱/食材是否含优质蛋白质。

    Args:
        recipe_or_ingredients: 食谱 dict（含 ingredients/name/protein 字段），
            或食材字符串列表。

    Returns:
        True 表示含优质蛋白。
    """
    if isinstance(recipe_or_ingredients, dict):
        if recipe_or_ingredients.get("protein"):
            return True
    ings, name = _ingredients_text(recipe_or_ingredients)
    # 逐条食材匹配，排除 鸡头米/鸡蛋花/鸭血糯 等假阳性
    for ing in ings:
        ing_str = str(ing)
        if any(ex in ing_str for ex in PROTEIN_EXCLUSIONS):
            continue
        if any(k in ing_str for k in PROTEIN_KEYWORDS):
            return True
    # 菜名匹配前先剔除排除词（避免"鸡蛋花茶"等误命中）
    name_clean = name
    for ex in PROTEIN_EXCLUSIONS:
        name_clean = name_clean.replace(ex, "")
    return any(k in name_clean for k in PROTEIN_KEYWORDS)


def protein_source_of(ingredients) -> str:
    """从食材列表中提取首个命中的蛋白食材名（用于展示"优质蛋白来源"）。

    Args:
        ingredients: 食材字符串列表。

    Returns:
        首个命中关键词的食材名（去掉剂量单位），未命中返回空串。
    """
    if not ingredients:
        return ""
    for ing in ingredients:
        ing_str = str(ing)
        if any(ex in ing_str for ex in PROTEIN_EXCLUSIONS):
            continue
        for kw in PROTEIN_KEYWORDS:
            if kw in ing_str:
                # 去掉剂量单位与数字，保留可读名（先数字后量词，避免"嫩豆腐1盒→嫩豆腐盒"）
                import re
                ing_str = re.sub(r"[0-9０-９]+", "", ing_str)
                for suffix in ("适量", "克", "个", "颗", "片", "瓣", "半只", "段", "块", "条",
                               "毫升", "包", "根", "只", "份", "杯", "盒", "袋", "把", "罐",
                               "瓶", "斤", "两", "枚", "勺", "碗"):
                    ing_str = ing_str.replace(suffix, "")
                return ing_str
    return ""


def protein_summary(recipes: list) -> list:
    """汇总多道菜的蛋白来源，供"今日蛋白质"小结展示。

    Args:
        recipes: 食谱 dict 列表。

    Returns:
        去重后的蛋白来源名列表（如 ['鲈鱼', '豆腐']）。
    """
    sources = []
    for r in recipes or []:
        if not r:
            continue
        src = r.get("protein") or protein_source_of(r.get("ingredients", []))
        if src and src not in sources:
            sources.append(src)
    return sources
