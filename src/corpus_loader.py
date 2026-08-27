#!/usr/bin/env python3
"""语料加载模块 - 负责加载、索引和管理健康知识语料库

职责单一：仅负责语料文件的读取、解析和内存索引构建，
不涉及搜索逻辑或业务推荐，与其他模块弱耦合。
"""

import json
import os
from typing import Any, Dict, List, Optional


CORPUS_FILES = {
    "diseases": "diseases.json",
    "subhealth": "subhealth.json",
    "dietary_therapy": "dietary_therapy.json",
    "foods": "foods.json",
    "constitutions": "constitutions.json",
    "seasonal": "seasonal.json",
    "prevention": "prevention.json",
    "solar_terms": "solar_terms.json",
    "lunar_calendar": "lunar_calendar.json",
    "tcm_theory": "tcm_theory.json",
    "regional_recipes": "regional_recipes.json",
    "health_teas": "health_teas.json",
}


class CorpusLoader:
    """健康知识语料加载器

    加载所有JSON语料文件，构建分类索引和全文索引，
    提供统一的数据访问接口。
    """

    def __init__(self, corpus_dir: Optional[str] = None):
        if corpus_dir is None:
            corpus_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "corpus",
            )
        self.corpus_dir = corpus_dir
        self._data: Dict[str, List[Dict[str, Any]]] = {}
        self._id_index: Dict[str, Dict[str, Dict[str, Any]]] = {}
        self._loaded = False

    def load(self) -> None:
        """加载所有语料文件并构建索引"""
        self._data = {}
        self._id_index = {}
        for category, filename in CORPUS_FILES.items():
            filepath = os.path.join(self.corpus_dir, filename)
            if not os.path.exists(filepath):
                self._data[category] = []
                self._id_index[category] = {}
                continue
            with open(filepath, "r", encoding="utf-8") as f:
                records = json.load(f)
            self._data[category] = records
            self._id_index[category] = {r["id"]: r for r in records if "id" in r}
        self._loaded = True

    def get_category(self, category: str) -> List[Dict[str, Any]]:
        """获取指定分类的所有记录"""
        self._ensure_loaded()
        return self._data.get(category, [])

    def iter_records(self, category: str):
        """统一遍历分类下的记录：
        - list 型语料（diseases/foods/regional_recipes等）逐条返回 dict 记录
        - dict 型语料（tcm_theory 等）只展开值为 list 的部分（如 moon_phases）
        - 其余（嵌套 dict 理论章节）跳过，避免被当记录遍历
        """
        self._ensure_loaded()
        data = self._data.get(category, [])
        if isinstance(data, list):
            for record in data:
                if isinstance(record, dict):
                    yield record
        elif isinstance(data, dict):
            for value in data.values():
                if isinstance(value, list):
                    for record in value:
                        if isinstance(record, dict):
                            yield record

    def get_by_id(self, category: str, record_id: str) -> Optional[Dict[str, Any]]:
        """根据ID获取指定分类的记录"""
        self._ensure_loaded()
        return self._id_index.get(category, {}).get(record_id)

    def get_all_categories(self) -> List[str]:
        """获取所有分类名称"""
        return list(CORPUS_FILES.keys())

    def get_stats(self) -> Dict[str, int]:
        """获取各分类记录数量统计（按可遍历记录计数）"""
        self._ensure_loaded()
        return {cat: sum(1 for _ in self.iter_records(cat)) for cat in self._data}

    def get_total_count(self) -> int:
        """获取总记录数"""
        self._ensure_loaded()
        return sum(1 for cat in self._data for _ in self.iter_records(cat))

    def _ensure_loaded(self) -> None:
        """确保语料已加载"""
        if not self._loaded:
            self.load()

    def search_by_name(self, category: str, name: str) -> List[Dict[str, Any]]:
        """在指定分类中按名称模糊搜索"""
        self._ensure_loaded()
        records = self._data.get(category, [])
        name_lower = name.lower()
        results = []
        for r in records:
            if name_lower in r.get("name", "").lower():
                results.append(r)
            aliases = r.get("aliases", [])
            if any(name_lower in a.lower() for a in aliases):
                results.append(r)
        return results

    def get_all_records(self) -> List[Dict[str, Any]]:
        """获取所有分类的所有记录（扁平化）"""
        self._ensure_loaded()
        all_records = []
        for category in self._data:
            for r in self.iter_records(category):
                record_copy = dict(r)
                record_copy["_category"] = category
                all_records.append(record_copy)
        return all_records
