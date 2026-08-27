#!/usr/bin/env python3
"""语料加载模块单元测试"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.corpus_loader import CorpusLoader, CORPUS_FILES


class TestCorpusLoader(unittest.TestCase):
    """语料加载器测试"""

    @classmethod
    def setUpClass(cls):
        cls.loader = CorpusLoader()
        cls.loader.load()

    def test_load_all_categories(self):
        """测试加载所有分类"""
        stats = self.loader.get_stats()
        self.assertEqual(len(stats), len(CORPUS_FILES))
        for category in CORPUS_FILES:
            self.assertIn(category, stats)
            self.assertGreater(stats[category], 0, f"{category} 应有数据")

    def test_total_count(self):
        """测试总记录数"""
        total = self.loader.get_total_count()
        self.assertGreater(total, 0)
        self.assertEqual(total, sum(self.loader.get_stats().values()))

    def test_get_category(self):
        """测试获取分类数据"""
        diseases = self.loader.get_category("diseases")
        self.assertIsInstance(diseases, list)
        self.assertGreater(len(diseases), 0)
        for d in diseases:
            self.assertIn("id", d)
            self.assertIn("name", d)

    def test_get_by_id(self):
        """测试按ID获取记录"""
        disease = self.loader.get_by_id("diseases", "hypertension")
        self.assertIsNotNone(disease)
        self.assertEqual(disease["name"], "高血压")

    def test_get_by_id_not_found(self):
        """测试不存在的ID返回None"""
        result = self.loader.get_by_id("diseases", "nonexistent")
        self.assertIsNone(result)

    def test_get_all_categories(self):
        """测试获取所有分类名称"""
        categories = self.loader.get_all_categories()
        self.assertEqual(len(categories), len(CORPUS_FILES))
        self.assertIn("diseases", categories)
        self.assertIn("foods", categories)

    def test_search_by_name(self):
        """测试按名称搜索"""
        results = self.loader.search_by_name("diseases", "高血压")
        self.assertGreater(len(results), 0)
        self.assertEqual(results[0]["name"], "高血压")

    def test_search_by_name_alias(self):
        """测试按别名搜索"""
        results = self.loader.search_by_name("diseases", "血压高")
        self.assertGreater(len(results), 0)

    def test_get_all_records(self):
        """测试获取所有扁平化记录"""
        all_records = self.loader.get_all_records()
        self.assertEqual(len(all_records), self.loader.get_total_count())
        for r in all_records:
            self.assertIn("_category", r)

    def test_disease_structure(self):
        """测试疾病数据结构完整性"""
        diseases = self.loader.get_category("diseases")
        required_fields = ["id", "name", "category", "symptoms", "causes",
                           "prevention", "protection", "recovery", "dietary_therapy",
                           "recommended_foods", "forbidden_foods", "lifestyle",
                           "exercise", "when_to_see_doctor"]
        for d in diseases:
            for field in required_fields:
                self.assertIn(field, d, f"疾病 {d.get('name')} 缺少字段 {field}")

    def test_food_structure(self):
        """测试食物数据结构完整性"""
        foods = self.loader.get_category("foods")
        required_fields = ["id", "name", "category", "nature", "flavor",
                           "meridian", "efficacy", "suitable_for", "taboo", "nutrition"]
        for f in foods:
            for field in required_fields:
                self.assertIn(field, f, f"食物 {f.get('name')} 缺少字段 {field}")

    def test_constitution_structure(self):
        """测试体质数据结构完整性"""
        constitutions = self.loader.get_category("constitutions")
        self.assertEqual(len(constitutions), 9)
        required_fields = ["id", "name", "character", "features", "common_diseases",
                           "health_advice", "dietary_advice", "exercise_advice"]
        for c in constitutions:
            for field in required_fields:
                self.assertIn(field, c, f"体质 {c.get('name')} 缺少字段 {field}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
