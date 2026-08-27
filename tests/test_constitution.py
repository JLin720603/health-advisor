#!/usr/bin/env python3
"""中医体质辨识模块单元测试"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.constitution import ConstitutionAssessment, OPTION_SCORES


class TestConstitutionAssessment(unittest.TestCase):
    """体质辨识测试"""

    @classmethod
    def setUpClass(cls):
        cls.assessor = ConstitutionAssessment()

    def test_get_all_questions(self):
        """测试获取所有题目"""
        questions = self.assessor.get_all_questions()
        self.assertGreater(len(questions), 0)
        for q in questions:
            self.assertIn("id", q)
            self.assertIn("constitution", q)
            self.assertIn("question", q)
            self.assertIn("options", q)
            self.assertEqual(len(q["options"]), 5)

    def test_question_count(self):
        """测试题目总数"""
        questions = self.assessor.get_all_questions()
        self.assertEqual(len(questions), 59)

    def test_get_questions_by_constitution(self):
        """测试按体质获取题目"""
        qs = self.assessor.get_questions_by_constitution("气虚质")
        self.assertEqual(len(qs), 8)
        for q in qs:
            self.assertIn("id", q)
            self.assertIn("question", q)

    def test_nine_constitutions(self):
        """测试九种体质都有题目"""
        constitutions = ["气虚质", "阳虚质", "阴虚质", "痰湿质",
                         "湿热质", "血瘀质", "气郁质", "特禀质"]
        for c in constitutions:
            qs = self.assessor.get_questions_by_constitution(c)
            self.assertGreater(len(qs), 0, f"{c} 应有题目")

    def test_option_scores(self):
        """测试选项分值"""
        self.assertEqual(OPTION_SCORES["没有"], 1)
        self.assertEqual(OPTION_SCORES["很少"], 2)
        self.assertEqual(OPTION_SCORES["有时"], 3)
        self.assertEqual(OPTION_SCORES["经常"], 4)
        self.assertEqual(OPTION_SCORES["总是"], 5)

    def test_calculate_score_all_no(self):
        """测试全部选'没有'的情况"""
        questions = self.assessor.get_all_questions()
        answers = {q["id"]: "没有" for q in questions}
        result = self.assessor.calculate_score(answers)
        self.assertIn("scores", result)
        self.assertIn("primary_constitution", result)
        self.assertIn("summary", result)
        for constitution, data in result["scores"].items():
            self.assertEqual(data["converted_score"], 0)
            self.assertEqual(data["judgment"], "否")

    def test_calculate_score_all_yes(self):
        """测试全部选'总是'的情况"""
        questions = self.assessor.get_all_questions()
        answers = {q["id"]: "总是" for q in questions}
        result = self.assessor.calculate_score(answers)
        for constitution, data in result["scores"].items():
            if constitution != "平和质":
                self.assertEqual(data["converted_score"], 100)
                self.assertEqual(data["judgment"], "是")

    def test_calculate_score_partial(self):
        """测试部分答题"""
        questions = self.assessor.get_all_questions()
        answers = {q["id"]: "有时" for q in questions[:20]}
        result = self.assessor.calculate_score(answers)
        self.assertIn("scores", result)
        total_answered = sum(d["answered_count"] for d in result["scores"].values())
        self.assertEqual(total_answered, 20)
        has_answers = [c for c, d in result["scores"].items() if d["answered_count"] > 0]
        self.assertGreater(len(has_answers), 0)

    def test_calculate_score_empty(self):
        """测试空答案"""
        result = self.assessor.calculate_score({})
        for data in result["scores"].values():
            self.assertEqual(data["answered_count"], 0)
            self.assertEqual(data["judgment"], "无法判定")

    def test_primary_constitution_determined(self):
        """测试主要体质判定"""
        questions = self.assessor.get_all_questions()
        qixu_ids = [q["id"] for q in questions if q["constitution"] == "气虚质"]
        answers = {}
        for q in questions:
            if q["id"] in qixu_ids:
                answers[q["id"]] = "总是"
            else:
                answers[q["id"]] = "没有"
        result = self.assessor.calculate_score(answers)
        self.assertEqual(result["primary_constitution"], "气虚质")

    def test_score_range(self):
        """测试得分范围0-100"""
        questions = self.assessor.get_all_questions()
        answers = {q["id"]: "有时" for q in questions}
        result = self.assessor.calculate_score(answers)
        for data in result["scores"].values():
            self.assertGreaterEqual(data["converted_score"], 0)
            self.assertLessEqual(data["converted_score"], 100)

    def test_summary_not_empty(self):
        """测试摘要不为空"""
        questions = self.assessor.get_all_questions()
        answers = {q["id"]: "有时" for q in questions}
        result = self.assessor.calculate_score(answers)
        self.assertTrue(len(result["summary"]) > 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
