"""节气/阴历/月相/中医理论（v2.4）功能测试"""
import os
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.calendar_util import (
    solar_to_lunar,
    get_moon_phase,
    get_current_solar_term,
    get_season,
)
from src.corpus_loader import CorpusLoader

CORPUS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "corpus")


class TestLunarCalendar(unittest.TestCase):
    """农历换算（1900-2100 表驱动）"""

    def test_known_spring_festivals(self):
        """14个已知春节日期抽样"""
        cases = [
            (1900, "正月初一", date(1900, 1, 31)),
            (1904, "正月初一", date(1904, 2, 16)),
            (1966, "正月初一", date(1966, 1, 21)),
            (1976, "正月初一", date(1976, 1, 31)),
            (1988, "正月初一", date(1988, 2, 17)),
            (2000, "正月初一", date(2000, 2, 5)),
            (2004, "正月初一", date(2004, 1, 22)),
            (2012, "正月初一", date(2012, 1, 23)),
            (2016, "正月初一", date(2016, 2, 8)),
            (2020, "正月初一", date(2020, 1, 25)),
            (2024, "正月初一", date(2024, 2, 10)),
            (2026, "正月初一", date(2026, 2, 17)),
            (2050, "正月初一", date(2050, 1, 23)),
            (2100, "正月初一", date(2100, 2, 9)),
        ]
        for year, expected, target in cases:
            lunar = solar_to_lunar(target)
            self.assertEqual(lunar["month_name"] + lunar["day_name"], expected,
                             f"{target} 应为{expected}，实际{lunar['month_name']}{lunar['day_name']}")

    def test_dragon_boat(self):
        """2024 端午 = 五月初五"""
        lunar = solar_to_lunar(date(2024, 6, 10))
        self.assertEqual(lunar["month_name"], "五月")
        self.assertEqual(lunar["day_name"], "初五")

    def test_mid_autumn(self):
        """2024 中秋 = 八月十五"""
        lunar = solar_to_lunar(date(2024, 9, 17))
        self.assertEqual(lunar["month_name"], "八月")
        self.assertEqual(lunar["day_name"], "十五")

    def test_current_date_lunar(self):
        """2026-08-26 = 农历七月十四（与全网黄历一致）"""
        lunar = solar_to_lunar(date(2026, 8, 26))
        self.assertEqual(lunar["month_name"], "七月")
        self.assertEqual(lunar["day_name"], "十四")


class TestMoonPhase(unittest.TestCase):
    """月相判断"""

    def test_full_moon(self):
        # 2026-08-26 农历七月十四 → 接近满月
        phase = get_moon_phase(14)
        self.assertIn("满月", phase)

    def test_new_moon(self):
        phase = get_moon_phase(1)
        self.assertIn("朔", phase)

    def test_first_quarter(self):
        phase = get_moon_phase(8)
        self.assertIn("上弦", phase)


class TestSolarTerm(unittest.TestCase):
    """节气判断"""

    def test_autumn_term(self):
        term = get_current_solar_term(date(2026, 8, 26))
        self.assertEqual(term["name"], "处暑")

    def test_spring_term(self):
        term = get_current_solar_term(date(2026, 2, 17))
        self.assertEqual(term["name"], "立春")

    def test_summer_term(self):
        term = get_current_solar_term(date(2026, 7, 7))
        self.assertEqual(term["name"], "小暑")

    def test_season(self):
        self.assertEqual(get_season(3), "春季")
        self.assertEqual(get_season(7), "夏季")
        self.assertEqual(get_season(10), "秋季")
        self.assertEqual(get_season(1), "冬季")


class TestTcmTheoryCorpus(unittest.TestCase):
    """中医理论/节气/农历语料"""

    @classmethod
    def setUpClass(cls):
        cls.loader = CorpusLoader(CORPUS_DIR)
        cls.loader.load()

    def test_solar_terms_24(self):
        terms = self.loader.get_category("solar_terms")
        self.assertEqual(len(terms), 24)
        for t in terms:
            self.assertIn("sanhou", t)
            self.assertIn("nature_change", t)
            self.assertIn("body_feel", t)
            self.assertIn("dietary_advice", t)

    def test_lunar_calendar_12(self):
        months = self.loader.get_category("lunar_calendar")
        self.assertEqual(len(months), 12)

    def test_tcm_theory_dict(self):
        theory = self.loader.get_category("tcm_theory")
        self.assertIsInstance(theory, dict)
        self.assertIn("theory", theory)
        self.assertIn("moon_phases", theory)
        self.assertEqual(len(theory["moon_phases"]), 5)

    def test_tcm_theory_iter_records(self):
        """dict型语料可通过iter_records遍历moon_phases"""
        records = list(self.loader.iter_records("tcm_theory"))
        self.assertEqual(len(records), 5)


if __name__ == "__main__":
    unittest.main()
