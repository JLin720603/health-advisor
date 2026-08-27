#!/usr/bin/env python3
"""健康顾问推荐引擎单元测试"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.corpus_loader import CorpusLoader
from src.search_engine import SearchEngine
from src.health_advisor import HealthAdvisor


class TestHealthAdvisor(unittest.TestCase):
    """健康顾问测试"""

    @classmethod
    def setUpClass(cls):
        cls.loader = CorpusLoader()
        cls.loader.load()
        cls.engine = SearchEngine(cls.loader)
        cls.advisor = HealthAdvisor(cls.loader, cls.engine)

    def test_get_disease_advice(self):
        """测试获取疾病建议"""
        advice = self.advisor.get_disease_advice("hypertension")
        self.assertIsNotNone(advice)
        self.assertIn("basic_info", advice)
        self.assertEqual(advice["basic_info"]["name"], "高血压")
        self.assertIn("prevention", advice)
        self.assertIn("protection", advice)
        self.assertIn("recovery", advice)
        self.assertIn("dietary_therapy", advice)

    def test_get_disease_advice_not_found(self):
        """测试不存在的疾病ID"""
        advice = self.advisor.get_disease_advice("nonexistent")
        self.assertIsNone(advice)

    def test_get_subhealth_advice(self):
        """测试获取亚健康建议"""
        advice = self.advisor.get_disease_advice("fatigue")
        self.assertIsNotNone(advice)
        self.assertEqual(advice["basic_info"]["name"], "慢性疲劳")

    def test_symptom_check(self):
        """测试症状自查"""
        result = self.advisor.symptom_check(["头晕", "头痛"])
        self.assertIn("matched_conditions", result)
        self.assertIn("general_advice", result)
        self.assertIn("disclaimer", result)
        self.assertGreater(len(result["matched_conditions"]), 0)

    def test_symptom_check_empty(self):
        """测试空症状自查"""
        result = self.advisor.symptom_check([])
        self.assertEqual(len(result["matched_conditions"]), 0)

    def test_get_constitution_advice(self):
        """测试获取体质建议"""
        advice = self.advisor.get_constitution_advice("c_qixu")
        self.assertIsNotNone(advice)
        self.assertIn("constitution", advice)
        self.assertEqual(advice["constitution"]["name"], "气虚质")

    def test_get_constitution_advice_not_found(self):
        """测试不存在的体质ID"""
        advice = self.advisor.get_constitution_advice("nonexistent")
        self.assertIsNone(advice)

    def test_get_seasonal_advice_all(self):
        """测试获取全部季节养生"""
        result = self.advisor.get_seasonal_advice()
        self.assertIn("seasons", result)
        self.assertEqual(len(result["seasons"]), 4)

    def test_get_seasonal_advice_specific(self):
        """测试获取指定季节养生"""
        result = self.advisor.get_seasonal_advice("春季")
        self.assertIsNotNone(result)
        self.assertEqual(result["season"], "春季")
        self.assertIn("health_principle", result)

    def test_get_daily_tip(self):
        """测试获取每日贴士"""
        tip = self.advisor.get_daily_tip()
        self.assertIsNotNone(tip)
        self.assertIn("title", tip)
        self.assertIn("content", tip)

    def test_get_food_info(self):
        """测试获取食物信息"""
        food = self.advisor.get_food_info("山药")
        self.assertIsNotNone(food)
        self.assertEqual(food["name"], "山药")

    def test_get_food_info_not_found(self):
        """测试不存在的食物"""
        food = self.advisor.get_food_info("不存在的食物xyz")
        self.assertIsNone(food)

    def test_get_recipe_info(self):
        """测试获取食疗方案信息"""
        recipe = self.advisor.get_recipe_info("dt_001")
        self.assertIsNotNone(recipe)
        self.assertEqual(recipe["name"], "四神汤")

    def test_related_recipes_in_advice(self):
        """测试疾病建议中包含相关食疗方案"""
        advice = self.advisor.get_disease_advice("hypertension")
        self.assertIn("related_recipes", advice)
        self.assertIsInstance(advice["related_recipes"], list)

    def test_related_foods_in_advice(self):
        """测试疾病建议中包含相关食物信息"""
        advice = self.advisor.get_disease_advice("hypertension")
        self.assertIn("related_foods", advice)
        self.assertIsInstance(advice["related_foods"], list)

    def test_disease_advice_has_warning(self):
        """测试疾病建议包含就医提示"""
        advice = self.advisor.get_disease_advice("hypertension")
        self.assertIn("when_to_see_doctor", advice)
        self.assertTrue(len(advice["when_to_see_doctor"]) > 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
