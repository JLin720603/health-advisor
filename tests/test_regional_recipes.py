"""地区食谱库（v2.4）功能测试"""
import json
import os
import sys
import unittest
from datetime import date, timedelta

# 项目根目录加入path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.corpus_loader import CorpusLoader
from src.meal_planner import (
    generate_regional_daily_menu,
    MEAL_TYPE_POOL,
)

CORPUS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "corpus")


class TestRegionalRecipesCorpus(unittest.TestCase):
    """食谱语料库结构与完整性"""

    @classmethod
    def setUpClass(cls):
        cls.loader = CorpusLoader(CORPUS_DIR)
        cls.loader.load()
        cls.recipes = cls.loader.get_category("regional_recipes") or []

    def test_corpus_registered(self):
        self.assertGreater(len(self.recipes), 0, "regional_recipes 未加载")
        # v2.7：1600 基础 + 595 老年优质蛋白食养 = 2195
        self.assertEqual(len(self.recipes), 2195, "应生成2195道食谱")

    def test_each_combo_protein_ge_30(self):
        """v2.7：每个地区×时令组合优质蛋白食谱 >= 30 道（老年蛋白保障）"""
        from collections import Counter, defaultdict
        from src.protein import has_quality_protein
        rc = Counter((r["region"], r["season"]) for r in self.recipes)
        pc = Counter((r["region"], r["season"]) for r in self.recipes if has_quality_protein(r))
        for region in ["华北", "东北", "华东", "华中", "华南", "西南", "西北", "港澳台"]:
            for season in ["春季", "夏季", "秋季", "冬季"]:
                self.assertGreaterEqual(rc.get((region, season), 0), 50,
                                        f"{region}-{season} 不足50道")
                self.assertGreaterEqual(pc.get((region, season), 0), 30,
                                        f"{region}-{season} 优质蛋白食谱不足30道")

    def test_protein_recipes_have_protein_field(self):
        """v2.7：老年优质蛋白食养菜均有 protein 字段与完整做法"""
        protein_recipes = [r for r in self.recipes if r.get("source") == "老年优质蛋白食养"]
        self.assertGreaterEqual(len(protein_recipes), 500, "蛋白菜数量不足")
        for r in protein_recipes:
            self.assertTrue(r.get("protein"), f"{r['id']} 缺 protein 字段")
            self.assertGreater(len(r.get("method", "")), 5, f"{r['id']} 缺做法")
            self.assertIn("优质蛋白补充", r.get("suitable_for", []),
                          f"{r['id']} 缺少优质蛋白补充标签")

    def test_region_season_cover_50(self):
        """每个地区×每个时令 >= 50 道"""
        from collections import Counter
        rc = Counter((r["region"], r["season"]) for r in self.recipes)
        for region in ["华北", "东北", "华东", "华中", "华南", "西南", "西北", "港澳台"]:
            for season in ["春季", "夏季", "秋季", "冬季"]:
                self.assertGreaterEqual(rc.get((region, season), 0), 50,
                                        f"{region}-{season} 不足50道")

    def test_all_fields_complete(self):
        required = ["id", "name", "region", "season", "dish_type", "type",
                    "ingredients", "method", "efficacy", "suitable_for", "taboo", "source"]
        for r in self.recipes:
            for field in required:
                self.assertIn(field, r, f"{r.get('id')} 缺字段 {field}")
            self.assertIsInstance(r["ingredients"], list)
            self.assertGreater(len(r["ingredients"]), 0, f"{r['name']} 无食材")
            self.assertGreater(len(r["method"]), 5, f"{r['name']} 无做法")

    def test_no_duplicate_ids(self):
        ids = [r["id"] for r in self.recipes]
        self.assertEqual(len(ids), len(set(ids)), "存在重复id")

    def test_ingredient_clean(self):
        """食材列表不得包含菜名本身（避免退化）；
        但允许菜名主料出现在食材中（如'赤小豆茯苓茶'含'赤小豆30克'属正常）
        """
        for r in self.recipes:
            for ing in r["ingredients"]:
                self.assertNotEqual(ing, r["name"], f"{r['name']} 菜名出现在食材中")
                # 食材应是"主料+量"或"主料"格式，不能是完整的菜名短语
                self.assertNotIn("汤" + "、", ing, f"{r['name']} 食材格式异常")
                self.assertLessEqual(len(ing), 15, f"{r['name']} 食材描述过长: {ing}")

    def test_dish_types_valid(self):
        valid_types = {"炖汤", "粥品", "菜式", "茶饮", "主食", "甜品", "酒"}
        for r in self.recipes:
            self.assertIn(r["type"], valid_types, f"{r['name']} 类型非法")


class TestRegionalDailyMenu(unittest.TestCase):
    """地区×时令一日三餐生成"""

    @classmethod
    def setUpClass(cls):
        cls.loader = CorpusLoader(CORPUS_DIR)
        cls.loader.load()
        cls.recipes = cls.loader.get_category("regional_recipes") or []

    def test_south_summer_menu(self):
        menu = generate_regional_daily_menu(
            self.recipes, region="华南", season="夏季",
            constitution="湿热", age=35, gender="女",
            target_date=date(2026, 8, 26),
        )
        self.assertTrue(menu["regional_recipe"])
        self.assertEqual(menu["region"], "华南")
        self.assertEqual(menu["season"], "夏季")
        meals = menu["meals"]
        # 早中晚餐+茶饮齐全
        for key in ["breakfast", "lunch", "dinner", "tea"]:
            self.assertIsNotNone(meals[key], f"{key} 为空")
        # 早餐为粥品或主食
        self.assertIn(meals["breakfast"]["dish_type"], ["粥品", "主食"])
        # 每道菜都有食材与做法
        for key, meal in meals.items():
            self.assertGreater(len(meal["ingredients"]), 0)
            self.assertGreater(len(meal["method"]), 5)

    def test_week_not_repeat(self):
        """一周7天三餐+茶饮基本不重样（菜名级）"""
        menus = []
        for d in range(7):
            menu = generate_regional_daily_menu(
                self.recipes, region="华南", season="夏季",
                constitution="湿热", age=35, gender="女",
                target_date=date(2026, 8, 20) + timedelta(days=d),
            )
            menus.append(menu)
        # 检查同名菜不在同一天内重复
        for menu in menus:
            names = [m["name"] for m in menu["meals"].values() if m]
            self.assertEqual(len(names), len(set(names)), f"{menu['date']} 同日菜名重复: {names}")
        # 收集7天所有菜名，统计重复率（允许少量重复，如茶饮）
        all_names = []
        for menu in menus:
            for m in menu["meals"].values():
                if m:
                    all_names.append(m["name"])
        from collections import Counter
        cnt = Counter(all_names)
        dup = {k: v for k, v in cnt.items() if v > 1}
        # 重复菜名数量占总菜名数应低于30%（允许少量重复）
        total = len(all_names)
        self.assertLessEqual(len(dup), total * 0.3, f"一周重复过多: {dup}")

    def test_region_specific_ingredients(self):
        """华南夏季应包含当地特色食材（冬瓜/薏米/土茯苓等）"""
        menu = generate_regional_daily_menu(
            self.recipes, region="华南", season="夏季",
            constitution="湿热", age=35, gender="女",
            target_date=date(2026, 8, 22),
        )
        text = "".join(m["name"] for m in menu["meals"].values() if m)
        # 至少一顿含广东夏季特色（冬瓜/薏米/老鸭等常见）
        self.assertTrue(any(kw in text for kw in ["冬瓜", "薏米", "绿豆", "老鸭", "荷叶"]),
                        f"华南夏季菜单缺乏地方特色: {text}")

    def test_meal_type_mapping(self):
        """餐次类型必须符合定位"""
        menu = generate_regional_daily_menu(
            self.recipes, region="华东", season="秋季",
            constitution="阴虚", age=55, gender="男",
            target_date=date(2026, 10, 12),
        )
        b = menu["meals"]["breakfast"]["dish_type"]
        self.assertIn(b, MEAL_TYPE_POOL["breakfast"], "早餐类型不符")
        t = menu["meals"]["tea"]["dish_type"]
        self.assertIn(t, MEAL_TYPE_POOL["tea"], "茶饮类型不符")

    def test_region_fallback(self):
        """未知地区应回退到全部食谱，不崩溃"""
        menu = generate_regional_daily_menu(
            self.recipes, region="未知地区", season="夏季",
            target_date=date(2026, 8, 26),
        )
        self.assertIsNotNone(menu["meals"]["lunch"])

    def test_senior_menu_protein_guarantee(self):
        """v2.7：老年（>=60岁）每日午餐与晚餐必须含优质蛋白，7天全部满足"""
        from src.protein import has_quality_protein
        for d in range(7):
            menu = generate_regional_daily_menu(
                self.recipes, region="华东", season=None,
                constitution="气虚质", age=70, gender="女",
                target_date=date(2026, 9, 1) + timedelta(days=d),
            )
            meals = menu["meals"]
            self.assertIsNotNone(meals["lunch"])
            self.assertIsNotNone(meals["dinner"])
            # 午餐/晚餐含蛋白
            self.assertTrue(meals["lunch"].get("has_protein"),
                            f"老年第{d}天午餐缺蛋白: {meals['lunch']['name']}")
            self.assertTrue(meals["dinner"].get("has_protein"),
                            f"老年第{d}天晚餐缺蛋白: {meals['dinner']['name']}")
            # 有蛋白小结
            self.assertTrue(menu.get("protein_tip"), "老年菜单应有蛋白建议")
            self.assertTrue(menu.get("protein_sources"), "老年菜单应有蛋白来源")

    def test_meal_protein_fields(self):
        """v2.7：每餐含 has_protein/protein_source 字段"""
        menu = generate_regional_daily_menu(
            self.recipes, region="华北", season="冬季",
            constitution="阳虚质", age=45, gender="男",
            target_date=date(2026, 12, 15),
        )
        for key, meal in menu["meals"].items():
            if meal:
                self.assertIn("has_protein", meal, f"{key} 缺 has_protein")
                self.assertIn("protein_source", meal, f"{key} 缺 protein_source")


if __name__ == "__main__":
    unittest.main()
