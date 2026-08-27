#!/usr/bin/env python3
"""知识检索引擎单元测试"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.corpus_loader import CorpusLoader
from src.search_engine import SearchEngine


class TestSearchEngine(unittest.TestCase):
    """搜索引测试"""

    @classmethod
    def setUpClass(cls):
        cls.loader = CorpusLoader()
        cls.loader.load()
        cls.engine = SearchEngine(cls.loader)

    def test_search_basic(self):
        """测试基本搜索"""
        results = self.engine.search("高血压")
        self.assertGreater(len(results), 0)
        self.assertEqual(results[0]["name"], "高血压")
        self.assertIn("_score", results[0])
        self.assertIn("_category", results[0])

    def test_search_with_category(self):
        """测试分类搜索"""
        results = self.engine.search("高血压", categories=["diseases"])
        self.assertGreater(len(results), 0)
        for r in results:
            self.assertEqual(r["_category"], "diseases")

    def test_search_limit(self):
        """测试搜索结果数量限制"""
        results = self.engine.search("养生", limit=5)
        self.assertLessEqual(len(results), 5)

    def test_search_empty_query(self):
        """测试空查询返回空"""
        results = self.engine.search("")
        self.assertEqual(len(results), 0)

    def test_search_no_results(self):
        """测试无匹配结果"""
        results = self.engine.search("不存在的疾病xyz123")
        self.assertEqual(len(results), 0)

    def test_search_multi_keyword(self):
        """测试多关键词搜索"""
        results = self.engine.search("头晕 头痛")
        self.assertGreater(len(results), 0)

    def test_search_by_symptoms(self):
        """测试按症状搜索"""
        results = self.engine.search_by_symptoms(["头晕", "头痛"])
        self.assertGreater(len(results), 0)
        for r in results:
            self.assertIn("_matched_symptoms", r)
            self.assertGreater(len(r["_matched_symptoms"]), 0)

    def test_search_by_symptoms_empty(self):
        """测试空症状列表"""
        results = self.engine.search_by_symptoms([])
        self.assertEqual(len(results), 0)

    def test_suggest(self):
        """测试搜索建议"""
        suggestions = self.engine.suggest("高血")
        self.assertGreater(len(suggestions), 0)
        for s in suggestions:
            self.assertIn("name", s)
            self.assertIn("category", s)

    def test_suggest_empty(self):
        """测试空查询建议"""
        suggestions = self.engine.suggest("")
        self.assertEqual(len(suggestions), 0)

    def test_suggest_limit(self):
        """测试建议数量限制"""
        suggestions = self.engine.suggest("养", limit=3)
        self.assertLessEqual(len(suggestions), 3)

    def test_search_score_ordering(self):
        """测试结果按评分排序"""
        results = self.engine.search("高血压", limit=10)
        if len(results) > 1:
            for i in range(len(results) - 1):
                self.assertGreaterEqual(results[i]["_score"], results[i + 1]["_score"])

    def test_extract_keywords(self):
        """测试关键词提取"""
        keywords = self.engine._extract_keywords("高血压 糖尿病,高血脂")
        self.assertIn("高血压", keywords)
        self.assertIn("糖尿病", keywords)
        self.assertIn("高血脂", keywords)

    def test_match_field_string(self):
        """测试字符串字段匹配"""
        score = self.engine._match_field("高血压", "高血压")
        self.assertEqual(score, 2.0)
        score = self.engine._match_field("高血压病", "高血压")
        self.assertEqual(score, 1.0)
        score = self.engine._match_field("糖尿病", "高血压")
        self.assertEqual(score, 0.0)

    def test_match_field_list(self):
        """测试列表字段匹配"""
        score = self.engine._match_field(["头晕", "头痛", "恶心"], "头晕")
        self.assertEqual(score, 2.0)
        score = self.engine._match_field(["头晕", "头痛"], "乏力")
        self.assertEqual(score, 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
