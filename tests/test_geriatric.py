#!/usr/bin/env python3
"""老年病关联层测试：中医语料 ↔ 常见老年病 关联、商城双维分类、晚餐餐次规范"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from src.geriatric import (
    match_geriatric, enrich_geriatric, product_health_cats,
    bundle_health_cats, GERIATRIC_DISEASES, DISEASE_GROUPS,
)
from src.meal_planner import MEAL_TYPE_POOL


class TestDiseaseKnowledgeBase:
    def test_disease_groups_cover_key_geriatric(self):
        """关键老年病必须覆盖"""
        for d in ["高血压", "糖尿病", "血脂异常", "冠心病/心梗预防", "慢阻肺/呼吸道",
                  "骨质疏松/强骨", "便秘/润肠", "失眠/安神"]:
            assert d in DISEASE_GROUPS, f"缺少老年病 {d}"

    def test_each_disease_has_tcm_and_advice(self):
        for d in GERIATRIC_DISEASES:
            assert d["tcm"], f"{d['name']} 缺少中医证型关键词"
            assert d["advice"], f"{d['name']} 缺少调理建议"
            assert d["ingredients"], f"{d['name']} 缺少食材清单"


class TestMatchGeriatric:
    def test_mai_dong_yin_er_tang_hits_hypertension(self):
        """用户示例：麦冬银耳汤（滋阴降火）应关联高血压/糖尿病等老年病"""
        item = {
            "name": "麦冬银耳汤",
            "efficacy": "滋阴降火，对阴虚火旺有辅助调理作用",
            "suitable_for": ["阴虚火旺", "口干"],
            "ingredients": ["麦冬8克", "银耳15克", "猪骨"],
        }
        matched = match_geriatric(item)
        diseases = [m["disease"] for m in matched]
        assert "高血压" in diseases
        assert "糖尿病" in diseases
        assert "慢阻肺/呼吸道" in diseases

    def test_ingredient_alone_does_not_trigger_corpus(self):
        """语料条目：仅食材命中不触发（避免过度匹配噪音）"""
        item = {"name": "测试菜", "efficacy": "普通家常菜", "suitable_for": [], "ingredients": ["山药"]}
        # 山药出现在多个疾病的食材清单，但无证型/功效文本 → 不应过度触发
        assert len(match_geriatric(item)) == 0

    def test_ingredient_can_trigger_for_product_fallback(self):
        """商品兜底：允许食材单独触发"""
        item = {"name": "决明子茶包", "efficacy": "", "suitable_for": []}
        matched = match_geriatric(item, allow_ingredient_trigger=True)
        assert any(m["disease"] == "高血压" for m in matched)

    def test_enrich_adds_geriatric_fields(self):
        item = {"name": "百合雪梨汤", "efficacy": "润肺止咳", "suitable_for": ["肺燥干咳"], "ingredients": ["百合", "雪梨"]}
        enrich_geriatric(item)
        assert "geriatric_diseases" in item
        assert "慢阻肺/呼吸道" in item["geriatric_diseases"]

    def test_disease_name_literal_match(self):
        """语料中直接写明的现代病名（如山药 suitable_for 含'糖尿病'）应强匹配"""
        item = {"name": "山药", "efficacy": "健脾益胃，滋肾益精", "suitable_for": ["脾虚腹泻", "糖尿病"], "ingredients": ["山药"]}
        matched = match_geriatric(item)
        diseases = [m["disease"] for m in matched]
        assert "糖尿病" in diseases
        assert any("对应糖尿病" in r for m in matched if m["disease"] == "糖尿病" for r in m["reasons"])


class TestProductHealth:
    def test_product_manual_map(self):
        hc = product_health_cats("宁夏枸杞")
        assert hc["health_primary"] == "老年眼病/明目"
        assert "糖尿病" in hc["health_cats"]

    def test_product_material_category_preserved(self):
        """商品在商城同时具备材料类型与健康功效两维信息（由API层合并）"""
        # 此处验证 ecommerce API 层：shop/products 返回含 category + health_cats
        from fastapi.testclient import TestClient
        from src.app import app
        client = TestClient(app)
        r = client.get("/api/shop/products")
        assert r.status_code == 200
        prods = r.json()["products"]
        assert prods, "商城应有商品"
        p = next(x for x in prods if x["name"] == "新疆红枣")
        assert p["category"] == "滋补食材"          # 材料类型（辅分类）
        assert p["health_primary"] == "气血不足/贫血"  # 中医辩证/老年病（主分类）
        assert "health_cats" in p

    def test_health_categories_endpoint(self):
        """老年病分组接口：含单品与套装，覆盖主要老年病"""
        from fastapi.testclient import TestClient
        from src.app import app
        client = TestClient(app)
        r = client.get("/api/shop/health-categories")
        assert r.status_code == 200
        data = r.json()
        names = [g["disease"] for g in data["groups"]]
        assert "高血压" in names
        assert "糖尿病" in names
        g = next(x for x in data["groups"] if x["disease"] == "高血压")
        assert g["products"], "高血压分组应含单品"
        assert g["bundles"], "高血压分组应含套装"

    def test_bundle_health_cats(self):
        hc = bundle_health_cats("四神汤汤包", "茯苓、山药、莲子、芡实搭配，健脾祛湿，养心安神。适合脾虚湿盛、食欲不振人群。",
                                ["铁棍山药", "莲子", "薏米"])
        assert "脾胃虚弱/消化" in hc["health_cats"]
        assert "health_primary" in hc

    def test_tea_list_geriatric_field(self):
        """茶饮列表返回老年病关联字段"""
        from fastapi.testclient import TestClient
        from src.app import app
        client = TestClient(app)
        r = client.get("/api/tea/list?limit=5")
        assert r.status_code == 200
        teas = r.json()["teas"]
        assert teas, "应有茶饮"
        assert "geriatric_diseases" in teas[0]

    def test_regional_recipe_geriatric_filter(self):
        """地区食谱支持老年病筛选"""
        from fastapi.testclient import TestClient
        from src.app import app
        client = TestClient(app)
        r = client.get("/api/recipes/regional", params={"geriatric": "高血压", "limit": 20})
        assert r.status_code == 200
        data = r.json()
        assert data["count"] > 0
        for rec in data["recipes"]:
            assert "高血压" in rec["geriatric_diseases"]


class TestDinnerMealType:
    def test_dinner_excludes_porridge(self):
        """晚餐不应推荐粥品（符合大众晚餐习惯），粥品仅限早餐"""
        assert "粥品" not in MEAL_TYPE_POOL["dinner"]
        assert "粥品" in MEAL_TYPE_POOL["breakfast"]

    def test_porridge_recipe_not_dinner(self):
        """酸枣仁粥不再标记为晚餐"""
        from src.meal_planner import RECIPE_META
        assert "dinner" not in RECIPE_META["dt_008"]["meal_types"]

    def test_daily_meals_dinner_not_porridge(self):
        """今日三餐 API：dinner 餐次类型不应为粥品"""
        from fastapi.testclient import TestClient
        from src.app import app
        client = TestClient(app)
        r = client.get("/api/today/meals", params={"region": "华南", "constitution": "湿热质"})
        assert r.status_code == 200
        meals = r.json()["meals"]
        assert meals["dinner"]["dish_type"] != "粥品"
        # 三餐均带老年病关联
        assert "geriatric_diseases" in meals["breakfast"]
