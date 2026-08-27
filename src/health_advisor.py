#!/usr/bin/env python3
"""健康顾问推荐引擎模块 - 基于知识的个性化健康建议生成

职责单一：仅负责推荐逻辑，根据用户输入（症状、体质、季节等）
从语料库中检索并组织相关健康建议。
不涉及搜索算法细节（依赖SearchEngine），不涉及HTTP接口。
"""

from typing import Any, Dict, List, Optional

from .corpus_loader import CorpusLoader
from .search_engine import SearchEngine


class HealthAdvisor:
    """健康养生顾问

    整合疾病知识、食疗方案、体质调理、节气养生等多维度信息，
    为用户提供结构化的健康建议。
    """

    def __init__(self, corpus_loader: CorpusLoader, search_engine: SearchEngine):
        self.corpus = corpus_loader
        self.search = search_engine

    def get_disease_advice(self, disease_id: str) -> Optional[Dict[str, Any]]:
        """获取指定疾病的完整健康建议

        整合疾病详情、相关食疗方案、推荐食物、禁忌食物等信息。
        """
        disease = self.corpus.get_by_id("diseases", disease_id)
        if not disease:
            disease = self.corpus.get_by_id("subhealth", disease_id)
        if not disease:
            return None

        category = "diseases" if self.corpus.get_by_id("diseases", disease_id) else "subhealth"

        related_recipes = self._find_related_recipes(disease)
        related_foods = self._find_related_foods(disease)

        return {
            "basic_info": {
                "id": disease.get("id"),
                "name": disease.get("name"),
                "category": disease.get("category", category),
                "symptoms": disease.get("symptoms", []),
                "causes": disease.get("causes", []),
            },
            "prevention": disease.get("prevention", []),
            "protection": disease.get("protection", []),
            "recovery": disease.get("recovery", []),
            "dietary_therapy": disease.get("dietary_therapy", []),
            "recommended_foods": disease.get("recommended_foods", []),
            "forbidden_foods": disease.get("forbidden_foods", []),
            "lifestyle": disease.get("lifestyle", ""),
            "exercise": disease.get("exercise", ""),
            "when_to_see_doctor": disease.get("when_to_see_doctor", ""),
            "related_recipes": related_recipes,
            "related_foods": related_foods,
        }

    def symptom_check(self, symptoms: List[str]) -> Dict[str, Any]:
        """根据症状进行初步健康分析

        返回可能相关的疾病/亚健康状态列表，以及通用建议。
        注意：这不是诊断，仅为健康科普参考。
        """
        if not symptoms:
            return {"matched_conditions": [], "general_advice": [], "disclaimer": ""}

        matched = self.search.search_by_symptoms(symptoms, limit=10)

        general_advice = [
            "以上分析仅供健康科普参考，不能替代专业医疗诊断",
            "如症状持续加重或出现紧急情况，请立即就医",
            "保持充足休息，多饮水，注意观察症状变化",
            "避免自行用药，尤其是处方药",
        ]

        return {
            "input_symptoms": symptoms,
            "matched_conditions": matched,
            "general_advice": general_advice,
            "disclaimer": "本结果基于知识库匹配，仅供参考，不构成医疗诊断。如有不适请及时就医。",
        }

    def get_constitution_advice(self, constitution_id: str) -> Optional[Dict[str, Any]]:
        """获取指定体质的调理建议"""
        constitution = self.corpus.get_by_id("constitutions", constitution_id)
        if not constitution:
            return None

        related_diseases = []
        for disease_name in constitution.get("common_diseases", []):
            results = self.search.search(disease_name, categories=["diseases", "subhealth"], limit=3)
            related_diseases.extend(results)

        related_recipes = self.search.search(
            constitution.get("name", ""), categories=["dietary_therapy"], limit=5
        )

        return {
            "constitution": constitution,
            "related_diseases": related_diseases[:5],
            "related_recipes": related_recipes,
        }

    def get_seasonal_advice(self, season: Optional[str] = None) -> Dict[str, Any]:
        """获取节气养生建议

        Args:
            season: 季节名称（春季/夏季/秋季/冬季），None则返回全部
        """
        seasonal_data = self.corpus.get_category("seasonal")
        if season:
            for item in seasonal_data:
                if item.get("season") == season:
                    return item
            return {}
        return {"seasons": seasonal_data}

    def get_daily_tip(self) -> Dict[str, Any]:
        """获取每日健康小贴士

        从预防保健知识中随机选取一条。
        """
        import random

        prevention = self.corpus.get_category("prevention")
        if not prevention:
            return {}
        return random.choice(prevention)

    def get_food_info(self, food_name: str) -> Optional[Dict[str, Any]]:
        """查询食物的详细信息"""
        results = self.corpus.search_by_name("foods", food_name)
        if results:
            return results[0]
        search_results = self.search.search(food_name, categories=["foods"], limit=1)
        if search_results:
            return search_results[0]
        return None

    def get_recipe_info(self, recipe_id: str) -> Optional[Dict[str, Any]]:
        """查询食疗方案的详细信息"""
        return self.corpus.get_by_id("dietary_therapy", recipe_id)

    def _find_related_recipes(self, disease: Dict[str, Any]) -> List[Dict[str, Any]]:
        """查找与疾病相关的食疗方案"""
        recipes = self.corpus.get_category("dietary_therapy")
        disease_name = disease.get("name", "")
        symptoms = disease.get("symptoms", [])
        recommended = disease.get("recommended_foods", [])

        scored = []
        for recipe in recipes:
            score = 0
            ingredients = " ".join(recipe.get("ingredients", []))
            suitable = " ".join(recipe.get("suitable_for", []))
            efficacy = recipe.get("efficacy", "")
            category = recipe.get("category", "")

            if disease_name in suitable or disease_name in efficacy:
                score += 10
            for sym in symptoms:
                if sym in suitable or sym in efficacy:
                    score += 3
            for food in recommended:
                if food in ingredients:
                    score += 2
            if category in disease.get("category", ""):
                score += 1

            if score > 0:
                recipe_copy = dict(recipe)
                recipe_copy["_relevance"] = score
                scored.append((score, recipe_copy))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [r[1] for r in scored[:5]]

    def _find_related_foods(self, disease: Dict[str, Any]) -> List[Dict[str, Any]]:
        """查找与疾病推荐食物相关的详细食物信息"""
        recommended = disease.get("recommended_foods", [])
        foods = self.corpus.get_category("foods")
        food_map = {f.get("name", ""): f for f in foods}

        related = []
        for food_name in recommended:
            if food_name in food_map:
                related.append(food_map[food_name])
            if len(related) >= 5:
                break
        return related
