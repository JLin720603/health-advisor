#!/usr/bin/env python3
"""动态推荐引擎 - 地域×季节×症状三维推荐

根据用户所在地区的地理气候、当前季节、以及症状，
动态推荐不同的食材、食谱和养生方案。
"""

from typing import Any, Dict, List, Optional

from .corpus_loader import CorpusLoader
from .search_engine import SearchEngine


# 中国主要地域气候特征与饮食偏好
REGION_PROFILES = {
    "华北": {
        "name": "华北地区",
        "climate": "温带季风气候，四季分明，春季多风干燥，夏季炎热多雨，秋季凉爽，冬季寒冷干燥",
        "characteristics": ["干燥多风", "温差大", "冬季寒冷", "春季多沙尘"],
        "dietary_focus": ["润肺润燥", "温补阳气", "健脾养胃"],
        "recommended_foods": ["梨", "百合", "银耳", "山药", "红枣", "核桃", "羊肉", "小米"],
        "avoid_foods": ["辛辣燥热", "生冷寒凉"],
        "common_issues": ["呼吸道疾病", "皮肤干燥", "便秘", "心脑血管疾病"],
    },
    "东北": {
        "name": "东北地区",
        "climate": "温带季风气候，冬季漫长严寒，夏季温暖短促，春秋季多风",
        "characteristics": ["冬季漫长", "严寒", "夏季短促", "森林资源丰富"],
        "dietary_focus": ["温阳散寒", "补肾壮骨", "高热量饮食"],
        "recommended_foods": ["羊肉", "牛肉", "生姜", "桂圆", "核桃", "人参", "黑木耳", "蘑菇"],
        "avoid_foods": ["生冷寒凉", "西瓜", "螃蟹"],
        "common_issues": ["心脑血管疾病", "关节炎", "呼吸道感染", "维生素D缺乏"],
    },
    "华东": {
        "name": "华东地区",
        "climate": "亚热带季风气候，温暖湿润，四季分明，梅雨季节潮湿",
        "characteristics": ["温暖湿润", "梅雨潮湿", "水网密布", "物产丰富"],
        "dietary_focus": ["健脾祛湿", "清热解暑", "滋阴润燥"],
        "recommended_foods": ["薏米", "冬瓜", "莲子", "山药", "鲫鱼", "绿茶", "竹笋", "茭白"],
        "avoid_foods": ["油腻厚味", "辛辣刺激"],
        "common_issues": ["湿气重", "胃肠道疾病", "皮肤病", "关节疼痛"],
    },
    "华中": {
        "name": "华中地区",
        "climate": "亚热带季风气候，夏季炎热，冬季湿冷，春秋季短",
        "characteristics": ["夏季炎热", "冬季湿冷", "湖泊众多", "鱼米之乡"],
        "dietary_focus": ["清热祛湿", "健脾和胃", "温补散寒"],
        "recommended_foods": ["莲藕", "莲子", "薏米", "鲫鱼", "鸭肉", "辣椒", "茶叶"],
        "avoid_foods": ["生冷寒凉", "油腻甜腻"],
        "common_issues": ["湿气重", "胃肠道疾病", "风湿病", "中暑"],
    },
    "华南": {
        "name": "华南地区",
        "climate": "亚热带/热带季风气候，高温多雨，长夏无冬，湿度大",
        "characteristics": ["高温多雨", "湿度大", "长夏短冬", "热带水果丰富"],
        "dietary_focus": ["清热解暑", "健脾祛湿", "滋阴降火"],
        "recommended_foods": ["冬瓜", "薏米", "绿豆", "荷叶", "凉茶", "椰子", "木瓜", "海鲜"],
        "avoid_foods": ["辛辣燥热", "温补食物", "油炸食品"],
        "common_issues": ["湿气重", "皮肤病", "胃肠道疾病", "中暑", "痛风"],
    },
    "西南": {
        "name": "西南地区",
        "climate": "亚热带高原季风气候，地形复杂，气候多样，多阴雨潮湿",
        "characteristics": ["多阴雨", "潮湿", "高原地形", "紫外线强", "饮食偏辣"],
        "dietary_focus": ["祛湿散寒", "健脾开胃", "活血化瘀"],
        "recommended_foods": ["辣椒", "花椒", "薏米", "红豆", "羊肉", "酸汤", "茶叶", "菌类"],
        "avoid_foods": ["生冷寒凉", "油腻甜腻"],
        "common_issues": ["风湿病", "胃肠道疾病", "高原反应", "皮肤病"],
    },
    "西北": {
        "name": "西北地区",
        "climate": "温带大陆性气候，干旱少雨，昼夜温差大，日照充足",
        "characteristics": ["干旱少雨", "昼夜温差大", "日照强", "风沙大", "高原"],
        "dietary_focus": ["滋阴润燥", "补水生津", "温补阳气"],
        "recommended_foods": ["羊肉", "牛肉", "枸杞", "红枣", "葡萄干", "哈密瓜", "百合", "蜂蜜"],
        "avoid_foods": ["辛辣燥热", "过咸食物"],
        "common_issues": ["皮肤干燥", "呼吸道疾病", "便秘", "心脑血管疾病", "高原反应"],
    },
    "港澳台": {
        "name": "港澳台地区",
        "climate": "亚热带/热带海洋性气候，高温多雨，湿度大，台风多",
        "characteristics": ["高温多雨", "湿度大", "海洋性气候", "中西饮食融合"],
        "dietary_focus": ["清热祛湿", "健脾和胃", "滋阴润燥"],
        "recommended_foods": ["冬瓜", "薏米", "绿豆", "凉茶", "海鲜", "煲汤", "水果"],
        "avoid_foods": ["辛辣燥热", "油炸食品", "温补食物"],
        "common_issues": ["湿气重", "皮肤病", "胃肠道疾病", "中暑"],
    },
}

SEASON_TO_MONTHS = {
    "春季": [3, 4, 5],
    "夏季": [6, 7, 8],
    "秋季": [9, 10, 11],
    "冬季": [12, 1, 2],
}

# 各年龄段推荐食材
AGE_GROUP_FOODS = {
    "儿童": ["山药", "莲子", "红枣", "核桃", "黑芝麻", "燕麦"],
    "青少年": ["核桃", "黑芝麻", "鸡蛋", "牛奶", "燕麦", "红枣"],
    "青年": ["玫瑰花茶", "莲子", "百合干", "山药", "绿茶", "燕麦"],
    "中年": ["黑木耳", "海带", "决明子", "燕麦", "山药", "薏米"],
    "老年": ["枸杞", "红枣", "山药", "黑芝麻", "核桃", "百合干"],
}

# 性别推荐食材
GENDER_FOODS = {
    "female": ["红枣", "当归", "枸杞", "玫瑰花茶", "红糖", "桂圆"],
    "male": ["枸杞", "黄芪", "核桃", "黑芝麻", "山药", "杜仲"],
}

# 各年龄段推荐食谱
AGE_GROUP_RECIPES = {
    "儿童": ["山药小米粥", "银耳莲子羹"],
    "青少年": ["黑芝麻核桃糊", "山药小米粥"],
    "青年": ["玫瑰花茶", "银耳莲子羹", "酸枣仁粥"],
    "中年": ["红豆薏米粥", "黑木耳炒山药", "决明子茶"],
    "老年": ["黄芪枸杞乌鸡汤", "当归生姜羊肉汤", "四神汤"],
}

# 性别推荐食谱
GENDER_RECIPES = {
    "female": ["当归生姜羊肉汤", "红枣桂圆茶", "黄芪枸杞乌鸡汤", "玫瑰花茶"],
    "male": ["黄芪枸杞乌鸡汤", "四神汤", "黑芝麻核桃糊"],
}


class DynamicRecommender:
    """动态推荐引擎

    综合考虑地域、季节、症状三个维度，
    推荐个性化的食材、食谱和养生方案。
    """

    def __init__(self, corpus_loader: CorpusLoader, search_engine: SearchEngine):
        self.corpus = corpus_loader
        self.search = search_engine

    def get_region_profile(self, region: str) -> Optional[Dict[str, Any]]:
        """获取地域特征档案"""
        return REGION_PROFILES.get(region)

    def get_all_regions(self) -> List[str]:
        """获取所有支持的地区"""
        return list(REGION_PROFILES.keys())

    def get_current_season(self, month: Optional[int] = None) -> str:
        """根据月份获取当前季节"""
        if month is None:
            from datetime import datetime
            month = datetime.now().month
        for season, months in SEASON_TO_MONTHS.items():
            if month in months:
                return season
        return "春季"

    def recommend(
        self,
        region: Optional[str] = None,
        season: Optional[str] = None,
        symptoms: Optional[List[str]] = None,
        constitution: Optional[str] = None,
        age: Optional[int] = None,
        gender: Optional[str] = None,
    ) -> Dict[str, Any]:
        """综合推荐

        Args:
            region: 用户所在地区
            season: 当前季节（不传则自动判断）
            symptoms: 症状列表
            constitution: 体质类型
            age: 年龄（从生日自动计算）
            gender: 性别 male/female

        Returns:
            包含推荐食材、食谱、养生建议的字典
        """
        if season is None:
            season = self.get_current_season()

        age_group = self._get_age_group(age)

        result = {
            "region": region,
            "season": season,
            "symptoms": symptoms or [],
            "constitution": constitution,
            "age": age,
            "age_group": age_group,
            "gender": gender,
            "region_profile": None,
            "seasonal_advice": None,
            "recommended_foods": [],
            "recommended_recipes": [],
            "related_diseases": [],
            "health_tips": [],
        }

        # 1. 地域特征
        region_profile = self.get_region_profile(region) if region else None
        if region_profile:
            result["region_profile"] = region_profile
            result["health_tips"].extend([
                f"{region_profile['name']}气候特点：{region_profile['climate']}",
                f"饮食重点：{'、'.join(region_profile['dietary_focus'])}",
            ])

        # 2. 季节养生
        seasonal_data = self.corpus.get_category("seasonal")
        for s in seasonal_data:
            if s.get("season") == season:
                result["seasonal_advice"] = s
                result["health_tips"].append(f"{season}养生原则：{s.get('health_principle', '')}")
                break

        # 3. 年龄性别健康提示
        if age_group:
            result["health_tips"].append(self._get_age_health_tip(age_group, gender))

        # 4. 推荐食材（地域+季节+症状+体质+年龄+性别综合）
        recommended_foods = self._recommend_foods(region_profile, season, symptoms, constitution, age, gender)
        result["recommended_foods"] = recommended_foods

        # 5. 推荐食谱（地域+季节+症状+体质+年龄+性别综合）
        recommended_recipes = self._recommend_recipes(region_profile, season, symptoms, constitution, age, gender)
        result["recommended_recipes"] = recommended_recipes

        # 6. 相关疾病/亚健康（症状匹配）
        if symptoms:
            matched = self.search.search_by_symptoms(symptoms, limit=5)
            result["related_diseases"] = matched

        return result

    def _get_age_group(self, age: Optional[int]) -> Optional[str]:
        """根据年龄划分年龄段"""
        if age is None:
            return None
        if age <= 12:
            return "儿童"
        elif age <= 18:
            return "青少年"
        elif age <= 35:
            return "青年"
        elif age <= 55:
            return "中年"
        else:
            return "老年"

    def _get_age_health_tip(self, age_group: str, gender: Optional[str]) -> str:
        """获取年龄段健康提示"""
        tips = {
            "儿童": "儿童处于生长发育期，需保证蛋白质、钙、维生素摄入，饮食均衡，不宜过度进补",
            "青少年": "青少年新陈代谢旺盛，需充足营养和能量，注意补铁补钙，避免挑食",
            "青年": "青年时期精力旺盛，应规律作息，避免熬夜，注意养肝护胃",
            "中年": "中年是健康转折期，需关注血压血脂血糖，清淡饮食，适度运动，预防慢性病",
            "老年": "老年人消化功能减弱，宜少食多餐，注意补钙和优质蛋白，预防骨质疏松和心脑血管疾病",
        }
        tip = tips.get(age_group, "")
        if gender == "female":
            if age_group in ("青年", "中年"):
                tip += "；女性注意补气血，经期前后避免生冷"
            elif age_group == "老年":
                tip += "；绝经后女性注意补钙预防骨质疏松"
        elif gender == "male":
            if age_group in ("中年", "老年"):
                tip += "；男性注意补肾益精，减少烟酒"
        return tip

    def _recommend_foods(
        self,
        region_profile: Optional[Dict],
        season: str,
        symptoms: Optional[List[str]],
        constitution: Optional[str],
        age: Optional[int] = None,
        gender: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """推荐食材"""
        all_foods = self.corpus.get_category("foods")
        age_group = self._get_age_group(age)
        scored = []

        for food in all_foods:
            score = 0
            reasons = []

            # 地域匹配
            if region_profile:
                region_foods = region_profile.get("recommended_foods", [])
                if food.get("name") in region_foods:
                    score += 5
                    reasons.append(f"适合{region_profile['name']}气候")

                # 地域禁忌
                avoid = region_profile.get("avoid_foods", [])
                if food.get("name") in avoid:
                    score -= 3

            # 季节匹配
            seasonal = self.corpus.get_category("seasonal")
            for s in seasonal:
                if s.get("season") == season:
                    recipes = s.get("recommended_recipes", [])
                    if any(food.get("name") in r for r in recipes):
                        score += 3
                        reasons.append(f"适合{season}食用")
                    break

            # 症状匹配
            if symptoms:
                suitable = food.get("suitable_for", [])
                for sym in symptoms:
                    if any(sym in s for s in suitable):
                        score += 4
                        reasons.append(f"有助于缓解{sym}")

            # 体质匹配
            if constitution:
                const_data = self.corpus.get_by_id("constitutions", constitution)
                if const_data:
                    advice = const_data.get("dietary_advice", "")
                    if food.get("name") in advice:
                        score += 3
                        reasons.append(f"适合{const_data.get('name')}体质")

            # 年龄匹配
            if age_group:
                age_foods = AGE_GROUP_FOODS.get(age_group, [])
                if food.get("name") in age_foods:
                    score += 2
                    reasons.append(f"适合{age_group}")

            # 性别匹配
            if gender:
                gender_foods = GENDER_FOODS.get(gender, [])
                if food.get("name") in gender_foods:
                    score += 2
                    reasons.append(f"适合{ '女性' if gender=='female' else '男性'}调理")

            if score > 0:
                food_copy = dict(food)
                food_copy["_recommend_score"] = score
                food_copy["_reasons"] = reasons
                scored.append((score, food_copy))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [f[1] for f in scored[:10]]

    def _recommend_recipes(
        self,
        region_profile: Optional[Dict],
        season: str,
        symptoms: Optional[List[str]],
        constitution: Optional[str],
        age: Optional[int] = None,
        gender: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """推荐食谱"""
        all_recipes = self.corpus.get_category("dietary_therapy")
        age_group = self._get_age_group(age)
        scored = []

        for recipe in all_recipes:
            score = 0
            reasons = []

            # 季节匹配
            seasonal = self.corpus.get_category("seasonal")
            for s in seasonal:
                if s.get("season") == season:
                    recipes = s.get("recommended_recipes", [])
                    if recipe.get("name") in recipes:
                        score += 4
                        reasons.append(f"适合{season}")
                    break

            # 症状匹配
            if symptoms:
                suitable = recipe.get("suitable_for", [])
                efficacy = recipe.get("efficacy", "")
                for sym in symptoms:
                    if any(sym in s for s in suitable) or sym in efficacy:
                        score += 5
                        reasons.append(f"有助于缓解{sym}")

            # 地域匹配
            if region_profile:
                focus = region_profile.get("dietary_focus", [])
                category = recipe.get("category", "")
                if any(f in category for f in focus):
                    score += 2
                    reasons.append(f"适合{region_profile['name']}饮食")

            # 体质匹配
            if constitution:
                const_data = self.corpus.get_by_id("constitutions", constitution)
                if const_data:
                    advice = const_data.get("dietary_advice", "")
                    if recipe.get("name") in advice:
                        score += 3
                        reasons.append(f"适合{const_data.get('name')}体质")

            # 年龄匹配
            if age_group:
                age_recipes = AGE_GROUP_RECIPES.get(age_group, [])
                if recipe.get("name") in age_recipes:
                    score += 2
                    reasons.append(f"适合{age_group}")

            # 性别匹配
            if gender:
                gender_recipes = GENDER_RECIPES.get(gender, [])
                if recipe.get("name") in gender_recipes:
                    score += 2
                    reasons.append(f"适合{'女性' if gender=='female' else '男性'}调理")

            if score > 0:
                recipe_copy = dict(recipe)
                recipe_copy["_recommend_score"] = score
                recipe_copy["_reasons"] = reasons
                scored.append((score, recipe_copy))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [r[1] for r in scored[:8]]
