#!/usr/bin/env python3
"""API集成测试 - 使用FastAPI TestClient"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from src.app import app


class TestAPI(unittest.TestCase):
    """API集成测试"""

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_check(self):
        """测试健康检查接口"""
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertIn("corpus_stats", data)
        self.assertIn("total_records", data)
        self.assertGreater(data["total_records"], 0)

    def test_stats(self):
        """测试统计接口"""
        response = self.client.get("/api/stats")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("total", data)
        self.assertIn("by_category", data)
        self.assertIn("categories", data)
        self.assertGreater(data["total"], 0)

    def test_search(self):
        """测试搜索接口"""
        response = self.client.get("/api/search", params={"q": "高血压"})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["query"], "高血压")
        self.assertGreater(data["count"], 0)
        self.assertIn("results", data)

    def test_search_with_category(self):
        """测试带分类的搜索"""
        response = self.client.get("/api/search", params={"q": "高血压", "category": "diseases"})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        for r in data["results"]:
            self.assertEqual(r["_category"], "diseases")

    def test_search_empty(self):
        """测试空搜索"""
        response = self.client.get("/api/search", params={"q": ""})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["count"], 0)

    def test_suggest(self):
        """测试搜索建议接口"""
        response = self.client.get("/api/suggest", params={"q": "高血"})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("suggestions", data)
        self.assertGreater(len(data["suggestions"]), 0)

    def test_list_diseases(self):
        """测试疾病列表接口"""
        response = self.client.get("/api/diseases")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("count", data)
        self.assertIn("diseases", data)
        self.assertGreater(data["count"], 0)

    def test_get_disease_detail(self):
        """测试疾病详情接口"""
        response = self.client.get("/api/diseases/hypertension")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("basic_info", data)
        self.assertEqual(data["basic_info"]["name"], "高血压")
        self.assertIn("prevention", data)
        self.assertIn("recovery", data)

    def test_get_disease_not_found(self):
        """测试不存在的疾病"""
        response = self.client.get("/api/diseases/nonexistent")
        self.assertEqual(response.status_code, 404)

    def test_list_subhealth(self):
        """测试亚健康列表接口"""
        response = self.client.get("/api/subhealth")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertGreater(data["count"], 0)

    def test_symptom_check(self):
        """测试症状自查接口"""
        response = self.client.post("/api/symptom-check", json={"symptoms": ["头晕", "头痛"]})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("matched_conditions", data)
        self.assertIn("general_advice", data)
        self.assertIn("disclaimer", data)

    def test_list_dietary_therapy(self):
        """测试食疗方案列表接口"""
        response = self.client.get("/api/dietary-therapy")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertGreater(data["count"], 0)

    def test_get_dietary_therapy_detail(self):
        """测试食疗方案详情接口"""
        response = self.client.get("/api/dietary-therapy/dt_001")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["name"], "四神汤")
        self.assertIn("ingredients", data)
        self.assertIn("method", data)

    def test_list_foods(self):
        """测试食物列表接口"""
        response = self.client.get("/api/foods")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertGreater(data["count"], 0)

    def test_get_food_detail(self):
        """测试食物详情接口"""
        response = self.client.get("/api/foods/山药")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["name"], "山药")

    def test_list_constitutions(self):
        """测试体质列表接口"""
        response = self.client.get("/api/constitutions")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["count"], 9)

    def test_get_constitution_advice(self):
        """测试体质建议接口"""
        response = self.client.get("/api/constitutions/c_qixu")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("constitution", data)
        self.assertEqual(data["constitution"]["name"], "气虚质")

    def test_constitution_questions(self):
        """测试体质问卷题目接口"""
        response = self.client.get("/api/constitution/questions")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["count"], 59)

    def test_constitution_assess(self):
        """测试体质评估接口"""
        answers = [{"question_id": i, "answer": "有时"} for i in range(1, 60)]
        response = self.client.post("/api/constitution/assess", json={"answers": answers})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("scores", data)
        self.assertIn("primary_constitution", data)
        self.assertIn("summary", data)

    def test_seasonal_all(self):
        """测试节气养生接口（全部）"""
        response = self.client.get("/api/seasonal")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("seasons", data)
        self.assertEqual(len(data["seasons"]), 4)

    def test_seasonal_specific(self):
        """测试指定季节养生接口"""
        response = self.client.get("/api/seasonal", params={"season": "春季"})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["season"], "春季")

    def test_prevention_list(self):
        """测试预防保健列表接口"""
        response = self.client.get("/api/prevention")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertGreater(data["count"], 0)

    def test_daily_tip(self):
        """测试每日贴士接口"""
        response = self.client.get("/api/daily-tip")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("title", data)
        self.assertIn("content", data)

    def test_categories(self):
        """测试分类列表接口"""
        response = self.client.get("/api/categories")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("categories", data)
        self.assertEqual(len(data["categories"]), 12)
        self.assertIn("health_teas", data["categories"])

    def test_index_page(self):
        """测试首页"""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)
