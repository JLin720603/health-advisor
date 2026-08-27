#!/usr/bin/env python3
"""日历模块 - 提供农历（阴历）、二十四节气、三候查询

独立模块，弱耦合：
- 农历转换：基于1900-2100年农历数据表
- 节气计算：基于标准日期表（含当日节气检测）
- 三候计算：根据节气日期推算当前所处候

仅供健康科普参考，不构成医疗诊断。
"""

import math
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

# ==================== 农历数据表（1900-2100年） ====================
# 每年一个16进制数，表示该年的农历信息：
# 低4位：闰月月份（0表示无闰月）
# 第5-16位：每月大小月（1=30天大月，0=29天小月），1月在前
LUNAR_INFO = [
    0x04bd8, 0x04ae0, 0x0a570, 0x054d5, 0x0d260, 0x0d950, 0x16554, 0x056a0, 0x09ad0, 0x055d2,  # 1900-1909
    0x04ae0, 0x0a5b6, 0x0a4d0, 0x0d250, 0x1d255, 0x0b540, 0x0d6a0, 0x0ada2, 0x095b0, 0x14977,  # 1910-1919
    0x04970, 0x0a4b0, 0x0b4b5, 0x06a50, 0x06d40, 0x1ab54, 0x02b60, 0x09570, 0x052f2, 0x04970,  # 1920-1929
    0x06566, 0x0d4a0, 0x0ea50, 0x06e95, 0x05ad0, 0x02b60, 0x186e3, 0x092e0, 0x1c8d7, 0x0c950,  # 1930-1939
    0x0d4a0, 0x1d8a6, 0x0b550, 0x056a0, 0x1a5b4, 0x025d0, 0x092d0, 0x0d2b2, 0x0a950, 0x0b557,  # 1940-1949
    0x06ca0, 0x0b550, 0x15355, 0x04da0, 0x0a5b0, 0x14573, 0x052b0, 0x0a9a8, 0x0e950, 0x06aa0,  # 1950-1959
    0x0aea6, 0x0ab50, 0x04b60, 0x0aae4, 0x0a570, 0x05260, 0x0f263, 0x0d950, 0x05b57, 0x056a0,  # 1960-1969
    0x096d0, 0x04dd5, 0x04ad0, 0x0a4d0, 0x0d4d4, 0x0d250, 0x0d558, 0x0b540, 0x0b6a0, 0x195a6,  # 1970-1979
    0x095b0, 0x049b0, 0x0a974, 0x0a4b0, 0x0b27a, 0x06a50, 0x06d40, 0x0af46, 0x0ab60, 0x09570,  # 1980-1989
    0x04af5, 0x04970, 0x064b0, 0x074a3, 0x0ea50, 0x06b58, 0x05ac0, 0x0ab60, 0x096d5, 0x092e0,  # 1990-1999
    0x0c960, 0x0d954, 0x0d4a0, 0x0da50, 0x07552, 0x056a0, 0x0abb7, 0x025d0, 0x092d0, 0x0cab5,  # 2000-2009
    0x0a950, 0x0b4a0, 0x0baa4, 0x0ad50, 0x055d9, 0x04ba0, 0x0a5b0, 0x15176, 0x052b0, 0x0a930,  # 2010-2019
    0x07954, 0x06aa0, 0x0ad50, 0x05b52, 0x04b60, 0x0a6e6, 0x0a4e0, 0x0d260, 0x0ea65, 0x0d530,  # 2020-2029
    0x05aa0, 0x076a3, 0x096d0, 0x04afb, 0x04ad0, 0x0a4d0, 0x1d0b6, 0x0d250, 0x0d520, 0x0dd45,  # 2030-2039
    0x0b5a0, 0x056d0, 0x055b2, 0x049b0, 0x0a577, 0x0a4b0, 0x0aa50, 0x1b255, 0x06d20, 0x0ada0,  # 2040-2049
    0x14b63, 0x09370, 0x049f8, 0x04970, 0x064b0, 0x168a6, 0x0ea50, 0x06b20, 0x1a6c4, 0x0aae0,  # 2050-2059
    0x0a2e0, 0x0d2e3, 0x0c960, 0x0d557, 0x0d4a0, 0x0da50, 0x05d55, 0x056a0, 0x0a6d0, 0x055d4,  # 2060-2069
    0x052d0, 0x0a9b8, 0x0a950, 0x0b4a0, 0x0b6a6, 0x0ad50, 0x055a0, 0x0aba4, 0x0a5b0, 0x052b0,  # 2070-2079
    0x0b273, 0x06930, 0x07337, 0x06aa0, 0x0ad50, 0x14b55, 0x04b60, 0x0a570, 0x054e4, 0x0d160,  # 2080-2089
    0x0e968, 0x0d520, 0x0daa0, 0x16aa6, 0x056d0, 0x04ae0, 0x0a9d4, 0x0a2d0, 0x0d150, 0x0f252,  # 2090-2099
    0x0d520,  # 2100
]

# 天干地支
TIANGAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
DIZHI = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
# 农历月份名称
LUNAR_MONTH_NAMES = ["正", "二", "三", "四", "五", "六", "七", "八", "九", "十", "冬", "腊"]
LUNAR_DAY_NAMES = [
    "初一", "初二", "初三", "初四", "初五", "初六", "初七", "初八", "初九", "初十",
    "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十",
    "廿一", "廿二", "廿三", "廿四", "廿五", "廿六", "廿七", "廿八", "廿九", "三十",
]

# ==================== 二十四节气日期表 ====================
# 简化：使用近似日期（每年±1天），用于判断当前所处节气
SOLAR_TERM_DATES = [
    ("立春", 2, 4), ("雨水", 2, 19), ("惊蛰", 3, 6), ("春分", 3, 21),
    ("清明", 4, 5), ("谷雨", 4, 20), ("立夏", 5, 6), ("小满", 5, 21),
    ("芒种", 6, 6), ("夏至", 6, 21), ("小暑", 7, 7), ("大暑", 7, 23),
    ("立秋", 8, 8), ("处暑", 8, 23), ("白露", 9, 8), ("秋分", 9, 23),
    ("寒露", 10, 8), ("霜降", 10, 24), ("立冬", 11, 7), ("小雪", 11, 22),
    ("大雪", 12, 7), ("冬至", 12, 22), ("小寒", 1, 6), ("大寒", 1, 20),
]


def _get_lunar_info(year: int) -> int:
    """获取某年的农历编码"""
    idx = year - 1900
    if idx < 0 or idx >= len(LUNAR_INFO):
        raise ValueError(f"农历数据仅支持1900-2100年，当前{year}年")
    return LUNAR_INFO[idx]


def _lunar_year_days(year: int) -> int:
    """计算农历某年的总天数"""
    info = _get_lunar_info(year)
    leap_month = info & 0x0f
    days = 0
    for i in range(1, 13):
        if info & (0x10000 >> i):
            days += 30
        else:
            days += 29
    if leap_month:
        if info & 0x10000:  # 闰月天数固定用 bit16 表示
            days += 30
        else:
            days += 29
    return days


def _leap_month(year: int) -> int:
    """返回农历某年的闰月月份（0表示无闰月）"""
    return _get_lunar_info(year) & 0x0f


def _month_days(year: int, month: int) -> int:
    """返回农历某年某月（非闰月）的天数"""
    info = _get_lunar_info(year)
    return 30 if (info & (0x10000 >> month)) else 29


def solar_to_lunar(solar_date: date) -> Dict[str, Any]:
    """公历转农历

    Returns:
        {year, month, day, is_leap, year_name(干支纪年), month_name, day_name, month_cn, day_cn}
    """
    # 基准日：1900年1月31日 = 农历1900年正月初一
    base = date(1900, 1, 31)
    offset = (solar_date - base).days

    if offset < 0 or offset > 160000:
        raise ValueError("日期超出农历支持范围")

    # 推算年份
    year = 1900
    while year < 2100:
        year_days = _lunar_year_days(year)
        if offset >= year_days:
            offset -= year_days
            year += 1
        else:
            break

    # 推算月份（含闰月处理）
    leap = _leap_month(year)
    month = 1
    is_leap = False
    # 按序生成该年的月序列：1月,2月,...,闰X月(若有),X+1月,...
    months_order = []
    for m in range(1, 13):
        months_order.append((m, False))
        if leap and m == leap:
            months_order.append((m, True))

    for m, l in months_order:
        # 该月天数：闰月天数固定用 bit16 表示
        if l:
            days_in_month = 30 if (_get_lunar_info(year) & 0x10000) else 29
        else:
            days_in_month = 30 if (_get_lunar_info(year) & (0x10000 >> m)) else 29
        if offset >= days_in_month:
            offset -= days_in_month
        else:
            month = m
            is_leap = l
            break

    day = offset + 1

    # 干支纪年
    ganzhi_year = TIANGAN[(year - 4) % 10] + DIZHI[(year - 4) % 12]

    return {
        "year": year,
        "month": month,
        "day": day,
        "is_leap": is_leap,
        "year_name": ganzhi_year,
        "month_name": LUNAR_MONTH_NAMES[month - 1] + "月",
        "day_name": LUNAR_DAY_NAMES[day - 1],
        "month_cn": LUNAR_MONTH_NAMES[month - 1],
        "day_cn": LUNAR_DAY_NAMES[day - 1],
        "monthly_sign": _get_month_alias(month),
    }


def _get_month_alias(month: int) -> str:
    """获取农历月份雅称"""
    aliases = {
        1: "孟春（寅月）", 2: "仲春（卯月）", 3: "季春（辰月）",
        4: "孟夏（巳月）", 5: "仲夏（午月）", 6: "季夏（未月）",
        7: "孟秋（申月）", 8: "仲秋（酉月）", 9: "季秋（戌月）",
        10: "孟冬（亥月）", 11: "仲冬（子月）", 12: "季冬（丑月）",
    }
    return aliases.get(month, "")


def get_moon_phase(lunar_day: int) -> str:
    """根据农历日判断月相"""
    if lunar_day == 1:
        return "朔（新月）"
    if lunar_day <= 6:
        return "新月期"
    if lunar_day <= 8:
        return "上弦月"
    if lunar_day <= 13:
        return "盈凸月"
    if lunar_day <= 16:
        return "望（满月）"
    if lunar_day <= 21:
        return "亏凸月"
    if lunar_day <= 23:
        return "下弦月"
    if lunar_day <= 27:
        return "残月期"
    return "晦（残月）"


def get_current_solar_term(today: Optional[date] = None) -> Dict[str, Any]:
    """返回当前所处节气及三候信息

    Returns:
        {name, month, approx_date, sanhou_index(当前候 1/2/3), days_into_term, next_term}
    """
    today = today or date.today()
    year = today.year

    # 构建今年和跨年的节气日期列表
    term_dates = []
    for name, month, day in SOLAR_TERM_DATES:
        for y in (year - 1, year, year + 1):
            term_dates.append((name, date(y, month, day)))

    # 排序找当前节气
    term_dates.sort(key=lambda x: x[1])
    current_term = None
    next_term = None
    for i, (name, d) in enumerate(term_dates):
        if d <= today:
            current_term = (name, d)
            if i + 1 < len(term_dates):
                next_term = term_dates[i + 1]
        if d > today and next_term is None:
            next_term = (name, d)

    if not current_term:
        current_term = term_dates[0]
        next_term = term_dates[1]

    # 计算在当前节气中的天数（1-15）
    days_into_term = (today - current_term[1]).days + 1
    days_into_term = max(1, min(days_into_term, 15))

    # 三候：每候5天
    sanhou_index = (days_into_term - 1) // 5 + 1
    sanhou_period = {1: "前5天", 2: "中5天", 3: "后5天"}[sanhou_index]

    return {
        "name": current_term[0],
        "date": current_term[1].isoformat(),
        "days_into_term": days_into_term,
        "sanhou_index": sanhou_index,
        "sanhou_period": sanhou_period,
        "next_term": {"name": next_term[0], "date": next_term[1].isoformat()},
    }


def get_season(month: int) -> str:
    """根据月份判断季节（含长夏）"""
    if month in (3, 4, 5):
        return "春季"
    if month in (6, 7, 8):
        return "夏季"
    if month in (9, 10, 11):
        return "秋季"
    return "冬季"
