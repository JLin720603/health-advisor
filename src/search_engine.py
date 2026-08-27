#!/usr/bin/env python3
"""知识检索引擎模块 - 基于关键词匹配和评分的全文检索

职责单一：仅负责搜索逻辑，包括关键词提取、匹配评分、结果排序。
不涉及语料加载（依赖CorpusLoader），不涉及业务推荐。
"""

import re
from typing import Any, Dict, List, Optional, Tuple

from .corpus_loader import CorpusLoader


class SearchEngine:
    """健康知识检索引擎

    支持多关键词搜索、分类筛选、结果评分排序。
    采用加权匹配算法：名称匹配 > 别名匹配 > 症状匹配 > 内容匹配。
    """

    FIELD_WEIGHTS = {
        "name": 10,
        "aliases": 8,
        "symptoms": 5,
        "category": 4,
        "efficacy": 4,
        "suitable_for": 4,
        "title": 8,
        "season": 6,
        "character": 3,
        "common_diseases": 4,
        "ingredients": 3,
        "content": 2,
        "_default": 1,
    }

    def __init__(self, corpus_loader: CorpusLoader):
        self.corpus = corpus_loader

    def search(
        self,
        query: str,
        categories: Optional[List[str]] = None,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        """执行全文搜索

        Args:
            query: 搜索关键词，支持空格分隔多关键词
            categories: 限定搜索分类，None表示全部分类
            limit: 返回结果数量上限

        Returns:
            按相关度排序的搜索结果列表，每条包含_score和_category字段
        """
        if not query or not query.strip():
            return []

        keywords = self._extract_keywords(query)
        if not keywords:
            return []

        target_categories = categories if categories else self.corpus.get_all_categories()
        scored_results: List[Tuple[float, Dict[str, Any]]] = []

        for category in target_categories:
            for record in self.corpus.iter_records(category):
                score = self._calculate_score(record, keywords)
                if score > 0:
                    record_copy = dict(record)
                    record_copy["_category"] = category
                    record_copy["_score"] = round(score, 2)
                    scored_results.append((score, record_copy))

        scored_results.sort(key=lambda x: x[0], reverse=True)
        return [r[1] for r in scored_results[:limit]]

    def search_by_symptoms(
        self,
        symptoms: List[str],
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        """根据症状列表搜索相关疾病和亚健康状态

        Args:
            symptoms: 症状关键词列表
            limit: 返回结果数量上限

        Returns:
            按匹配症状数量排序的结果列表
        """
        if not symptoms:
            return []

        target_categories = ["diseases", "subhealth"]
        scored_results: List[Tuple[int, float, Dict[str, Any]]] = []

        for category in target_categories:
            for record in self.corpus.iter_records(category):
                record_symptoms = record.get("symptoms", [])
                matched = []
                for sym in symptoms:
                    for rs in record_symptoms:
                        if sym in rs or rs in sym:
                            matched.append(sym)
                            break
                if matched:
                    match_count = len(set(matched))
                    score = match_count * 10 + len(record_symptoms) * 0.1
                    record_copy = dict(record)
                    record_copy["_category"] = category
                    record_copy["_matched_symptoms"] = list(set(matched))
                    record_copy["_score"] = round(score, 2)
                    scored_results.append((match_count, score, record_copy))

        scored_results.sort(key=lambda x: (x[0], x[1]), reverse=True)
        return [r[2] for r in scored_results[:limit]]

    def suggest(self, query: str, limit: int = 10) -> List[Dict[str, str]]:
        """搜索建议（自动补全）

        Args:
            query: 输入的部分关键词
            limit: 返回建议数量

        Returns:
            建议列表，每项包含name和category
        """
        if not query or not query.strip():
            return []

        query_lower = query.lower()
        suggestions = []
        seen = set()

        for category in self.corpus.get_all_categories():
            for record in self.corpus.iter_records(category):
                name = record.get("name", "")
                if query_lower in name.lower() and name not in seen:
                    suggestions.append({"name": name, "category": category, "id": record.get("id", "")})
                    seen.add(name)
                    if len(suggestions) >= limit:
                        return suggestions
                aliases = record.get("aliases", [])
                for alias in aliases:
                    if query_lower in alias.lower() and alias not in seen:
                        suggestions.append({"name": alias, "category": category, "id": record.get("id", "")})
                        seen.add(alias)
                        if len(suggestions) >= limit:
                            return suggestions

        return suggestions

    def _extract_keywords(self, query: str) -> List[str]:
        """从查询字符串中提取关键词

        支持中文和英文，按空格、标点符号分割。
        保留2字以上的中文词和3字以上的英文词。
        """
        query = query.strip()
        raw_tokens = re.split(r"[\s,，、;；。.!！?？]+", query)
        keywords = []
        for token in raw_tokens:
            token = token.strip()
            if not token:
                continue
            if re.search(r"[\u4e00-\u9fff]", token):
                if len(token) >= 1:
                    keywords.append(token)
            else:
                if len(token) >= 2:
                    keywords.append(token.lower())
        return list(dict.fromkeys(keywords))

    def _calculate_score(self, record: Dict[str, Any], keywords: List[str]) -> float:
        """计算记录与关键词的匹配评分

        采用加权字段匹配：不同字段有不同权重，
        完全匹配 > 部分匹配，多关键词匹配累加。
        """
        total_score = 0.0
        for keyword in keywords:
            keyword_lower = keyword.lower()
            for field, value in record.items():
                if field.startswith("_"):
                    continue
                weight = self.FIELD_WEIGHTS.get(field, self.FIELD_WEIGHTS["_default"])
                field_score = self._match_field(value, keyword_lower)
                total_score += field_score * weight
        return total_score

    def _match_field(self, value: Any, keyword: str) -> float:
        """计算单个字段与关键词的匹配程度

        Returns:
            0.0 不匹配
            1.0 部分匹配（关键词出现在字段值中）
            2.0 完全匹配（关键词等于字段值）
        """
        if isinstance(value, str):
            value_lower = value.lower()
            if keyword == value_lower:
                return 2.0
            if keyword in value_lower:
                return 1.0
            return 0.0
        elif isinstance(value, list):
            max_score = 0.0
            for item in value:
                score = self._match_field(item, keyword)
                if score > max_score:
                    max_score = score
                if max_score >= 2.0:
                    break
            return max_score
        elif isinstance(value, dict):
            max_score = 0.0
            for v in value.values():
                score = self._match_field(v, keyword)
                if score > max_score:
                    max_score = score
                if max_score >= 2.0:
                    break
            return max_score
        return 0.0
