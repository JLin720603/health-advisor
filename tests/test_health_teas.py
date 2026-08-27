#!/usr/bin/env python3
"""养生健康茶饮语料库与推荐专项测试"""

import os
import sys
import unittest
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from src.app import app
from src.corpus_loader import CorpusLoader
from src.meal_planner import generate_regional_daily_menu, generate_week_menu

REGIONS = ["华北", "东北", "华东", "华中", "华南", "西南", "西北", "港澳台"]
SEASONS = ["春季", "夏季", "秋季", "冬季"]
ALL_SYMPTOMS = ["气虚", "血虚", "阴虚", "阳虚", "脾虚", "湿气重", "湿热", "痰湿",
                "气滞", "血瘀", "肝郁", "失眠", "心悸", "咳嗽", "咽干", "便秘",
                "腹泻", "胃痛", "头痛", "腰膝酸软", "畏寒", "易感冒", "水肿", "视物模糊"]


def _load_teas():
    loader = CorpusLoader()
    loader.load()
    return loader.get_category("health_teas") or []


class TestTeaCorpus(unittest.TestCase):
    """语料库结构与数量校验"""

    @classmethod
    def setUpClass(cls):
        cls.teas = _load_teas()

    def test_corpus_loaded(self):
        """语料库非空且经 loader 可加载"""
        self.assertGreater(len(self.teas), 600)

    def test_id_unique(self):
        """全局 id 唯一"""
        ids = [t["id"] for t in self.teas]
        self.assertEqual(len(ids), len(set(ids)))

    def test_per_combo_count(self):
        """每个（地区×时令）组合不少于 18 道（支撑每日一茶、周内不重样）"""
        counts = Counter((t["region"], t["season"]) for t in self.teas)
        for r in REGIONS:
            for s in SEASONS:
                self.assertGreaterEqual(counts.get((r, s), 0), 18,
                                        f"{r}-{s} 仅 {counts.get((r, s), 0)} 道")

    def test_no_dup_name_per_combo(self):
        """同一组合内不重名"""
        for r in REGIONS:
            for s in SEASONS:
                names = [t["name"] for t in self.teas
                         if t["region"] == r and t["season"] == s]
                self.assertEqual(len(names), len(set(names)), f"{r}-{s} 出现重名")

    def test_required_fields(self):
        """必填字段完整且含完整制作方法"""
        for t in self.teas:
            for f in ("id", "name", "region", "season", "type", "ingredients",
                      "method", "efficacy", "suitable_for", "taboo"):
                self.assertTrue(t.get(f), f"{t.get('id')} 缺字段 {f}")
            self.assertEqual(t["type"], "茶饮")
            self.assertGreater(len(t["method"]), 10, f"{t['id']} 制作方法过短")
            self.assertGreaterEqual(len(t["ingredients"]), 1, f"{t['id']} 食材不足")

    def test_symptom_coverage(self):
        """每个（地区×时令）组合覆盖全部核心症状"""
        for r in REGIONS:
            for s in SEASONS:
                covered = set()
                for t in self.teas:
                    if t["region"] == r and t["season"] == s:
                        covered.update(t["suitable_for"])
                missing = [x for x in ALL_SYMPTOMS
                           if not any(x in c for c in covered)]
                self.assertEqual(missing, [], f"{r}-{s} 缺失症状 {missing}")


class TestTeaRecommendation(unittest.TestCase):
    """茶饮推荐逻辑：每日一款、按地区时令体质、周内不重样"""

    @classmethod
    def setUpClass(cls):
        loader = CorpusLoader()
        loader.load()
        cls.regional = loader.get_category("regional_recipes") or []
        cls.teas = loader.get_category("health_teas") or []

    def test_daily_menu_tea_from_tea_lib(self):
        """地区×时令菜单的茶饮来自独立养生茶饮库"""
        menu = generate_regional_daily_menu(
            self.regional, region="华南", season="夏季",
            constitution="湿热质", health_teas=self.teas,
        )
        tea = menu["meals"].get("tea") or {}
        self.assertTrue(tea, "菜单缺少茶饮")
        self.assertIn(tea["name"], [t["name"] for t in self.teas])

    def test_week_tea_no_repeat(self):
        """一周 7 天茶饮不重样（跨天共享 used_tea_names）"""
        from datetime import date, timedelta
        used = set()
        names = []
        for d in range(7):
            menu = generate_regional_daily_menu(
                self.regional, region="华东", season=None,
                constitution="阴虚质", target_date=date.today() + timedelta(days=d),
                health_teas=self.teas, used_tea_names=used,
            )
            tea = menu["meals"].get("tea") or {}
            if tea:
                names.append(tea["name"])
        self.assertGreaterEqual(len(names), 7, f"7 天应各有茶饮，实际 {len(names)}")
        self.assertEqual(len(names), len(set(names)), f"出现重复茶饮: {names}")

    def test_all_combos_week_tea_no_repeat(self):
        """全地区×全时令×全体质组合，一周 7 天茶饮全部不重样"""
        from datetime import date, timedelta
        regions = ["华北", "东北", "华东", "华中", "华南", "西南", "西北", "港澳台"]
        cons = ["气虚质", "阳虚质", "阴虚质", "痰湿质", "湿热质", "血瘀质", "气郁质", "特禀质"]
        for r in regions:
            for c in cons:
                for s in SEASONS:
                    used, names = set(), []
                    for d in range(7):
                        menu = generate_regional_daily_menu(
                            self.regional, region=r, season=s, constitution=c,
                            target_date=date(2026, 1, 1) + timedelta(days=d),
                            health_teas=self.teas, used_tea_names=used,
                        )
                        tea = menu["meals"].get("tea") or {}
                        if tea:
                            names.append(tea["name"])
                    self.assertEqual(len(names), 7, f"{r}-{s}-{c} 茶饮不足7天")
                    self.assertEqual(len(names), len(set(names)),
                                     f"{r}-{s}-{c} 周内茶饮重复: {names}")

    def test_matched_first(self):
        """对症茶优先：只要本周还有未用的对症茶，每日茶必对症"""
        from datetime import date, timedelta
        used = set()
        for d in range(5):
            menu = generate_regional_daily_menu(
                self.regional, region="华南", season="夏季",
                constitution="湿热质", target_date=date(2026, 7, 10) + timedelta(days=d),
                health_teas=self.teas, used_tea_names=used,
            )
            tea = menu["meals"].get("tea") or {}
            tags = " ".join(tea.get("suitable_for", []))
            self.assertTrue("湿热" in tags or "湿气重" in tags,
                            f"第{d}天茶饮不对症: {tea.get('name')}")

    def test_constitution_preference(self):
        """体质对症的茶饮应优先被选中（统计上对症茶被选概率更高）"""
        from datetime import date, timedelta
        # 湿热体质：连续10天抽查，选中茶应对症或有湿热标签
        used = set()
        matched = 0
        total = 0
        for d in range(10):
            menu = generate_regional_daily_menu(
                self.regional, region="华南", season="夏季",
                constitution="湿热质", target_date=date.today() + timedelta(days=d),
                health_teas=self.teas, used_tea_names=used,
            )
            tea = menu["meals"].get("tea") or {}
            if not tea:
                continue
            total += 1
            tags = " ".join(tea.get("suitable_for", []))
            if "湿热" in tags or "湿气重" in tags:
                matched += 1
        self.assertGreaterEqual(matched, 4, f"10天中湿热对症茶仅 {matched}/{total}")


class TestTeaAPI(unittest.TestCase):
    """茶饮接口集成测试"""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_tea_daily_anonymous(self):
        """未登录也可获取今日养生茶"""
        resp = self.client.get("/api/tea/daily")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("tea", data)
        tea = data["tea"]
        self.assertTrue(tea)
        self.assertTrue(tea["name"])
        self.assertGreater(len(tea["method"]), 10)
        self.assertTrue(tea["ingredients"])

    def test_tea_list_filters(self):
        """按地区+时令+症状筛选茶饮"""
        resp = self.client.get("/api/tea/list", params={
            "region": "华南", "season": "夏季", "symptom": "失眠", "limit": 20,
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreaterEqual(data["total"], 1)
        for t in data["teas"]:
            self.assertEqual(t["region"], "华南")
            self.assertEqual(t["season"], "夏季")

    def test_tea_list_dedup(self):
        """列表接口按组合去重"""
        resp = self.client.get("/api/tea/list", params={"limit": 100})
        data = resp.json()
        keys = [(t["region"], t["season"], t["name"]) for t in data["teas"]]
        self.assertEqual(len(keys), len(set(keys)))

    def test_corpus_stats_include_tea(self):
        """语料统计包含健康茶饮"""
        resp = self.client.get("/api/health")
        data = resp.json()
        stats = data.get("corpus_stats") or {}
        self.assertGreater(stats.get("health_teas", 0), 600)


if __name__ == "__main__":
    unittest.main()
