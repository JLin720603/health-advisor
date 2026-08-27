#!/usr/bin/env python3
"""中医体质辨识模块 - 基于国家标准《中医体质分类与判定》

职责单一：仅负责体质问卷的题目管理和评分计算，
不涉及语料加载或推荐逻辑。
"""

from typing import Any, Dict, List, Optional


CONSTITUTION_QUESTIONS = {
    "气虚质": [
        {"id": 1, "question": "您容易疲乏吗？", "reverse": False},
        {"id": 2, "question": "您容易气短（呼吸短促，接不上气）吗？", "reverse": False},
        {"id": 3, "question": "您容易心慌吗？", "reverse": False},
        {"id": 4, "question": "您容易头晕或站起时晕眩吗？", "reverse": False},
        {"id": 5, "question": "您比别人容易患感冒吗？", "reverse": False},
        {"id": 6, "question": "您喜欢安静、懒得说话吗？", "reverse": False},
        {"id": 7, "question": "您说话声音低弱无力吗？", "reverse": False},
        {"id": 8, "question": "您活动量稍大就容易出虚汗吗？", "reverse": False},
    ],
    "阳虚质": [
        {"id": 9, "question": "您手脚发凉吗？", "reverse": False},
        {"id": 10, "question": "您胃脘部、背部或腰膝部怕冷吗？", "reverse": False},
        {"id": 11, "question": "您感到怕冷、衣服比别人穿得多吗？", "reverse": False},
        {"id": 12, "question": "您比一般人耐受不了寒冷吗？", "reverse": False},
        {"id": 13, "question": "您比别人容易患感冒吗？", "reverse": False},
        {"id": 14, "question": "您吃（喝）凉的东西会感到不舒服或者怕吃（喝）凉东西吗？", "reverse": False},
        {"id": 15, "question": "您受凉或吃（喝）凉的东西后，容易腹泻（拉肚子）吗？", "reverse": False},
    ],
    "阴虚质": [
        {"id": 16, "question": "您感到手脚心发热吗？", "reverse": False},
        {"id": 17, "question": "您感觉身体、脸上发热吗？", "reverse": False},
        {"id": 18, "question": "您皮肤或口唇干吗？", "reverse": False},
        {"id": 19, "question": "您口唇的颜色比一般人红吗？", "reverse": False},
        {"id": 20, "question": "您容易便秘或大便干燥吗？", "reverse": False},
        {"id": 21, "question": "您面部两颧潮红或偏红吗？", "reverse": False},
        {"id": 22, "question": "您感到眼睛干涩吗？", "reverse": False},
        {"id": 23, "question": "您感到口干咽燥、总想喝水吗？", "reverse": False},
    ],
    "痰湿质": [
        {"id": 24, "question": "您感到胸闷或腹部胀满吗？", "reverse": False},
        {"id": 25, "question": "您感到身体沉重不轻松或不爽快吗？", "reverse": False},
        {"id": 26, "question": "您腹部肥满松软吗？", "reverse": False},
        {"id": 27, "question": "您有额部油脂分泌多的现象吗？", "reverse": False},
        {"id": 28, "question": "您上眼睑比别人肿（仍轻微隆起的现象）吗？", "reverse": False},
        {"id": 29, "question": "您嘴里有黏黏的感觉吗？", "reverse": False},
        {"id": 30, "question": "您平时痰多，特别是咽喉部总感到有痰堵着吗？", "reverse": False},
        {"id": 31, "question": "您舌苔厚腻或有舌苔厚厚的感觉吗？", "reverse": False},
    ],
    "湿热质": [
        {"id": 32, "question": "您面部或鼻部有油腻感或者油亮发光吗？", "reverse": False},
        {"id": 33, "question": "您容易生痤疮或疮疖吗？", "reverse": False},
        {"id": 34, "question": "您感到口苦或嘴里有异味吗？", "reverse": False},
        {"id": 35, "question": "您大便黏滞不爽、有解不尽的感觉吗？", "reverse": False},
        {"id": 36, "question": "您小便时尿道有发热感、尿色浓（深）吗？", "reverse": False},
        {"id": 37, "question": "您带下色黄（白带颜色发黄）吗？（女性）", "reverse": False},
        {"id": 38, "question": "您阴囊部位潮湿吗？（男性）", "reverse": False},
    ],
    "血瘀质": [
        {"id": 39, "question": "您的皮肤在不知不觉中会出现青紫瘀斑（皮下出血）吗？", "reverse": False},
        {"id": 40, "question": "您两颧部有细微红丝吗？", "reverse": False},
        {"id": 41, "question": "您身体上有哪里疼痛吗？", "reverse": False},
        {"id": 42, "question": "您面色晦黯或容易出现褐斑吗？", "reverse": False},
        {"id": 43, "question": "您容易有黑眼圈吗？", "reverse": False},
        {"id": 44, "question": "您容易忘事（健忘）吗？", "reverse": False},
        {"id": 45, "question": "您口唇颜色偏黯吗？", "reverse": False},
    ],
    "气郁质": [
        {"id": 46, "question": "您感到闷闷不乐、情绪低沉吗？", "reverse": False},
        {"id": 47, "question": "您容易精神紧张、焦虑不安吗？", "reverse": False},
        {"id": 48, "question": "您多愁善感、感情脆弱吗？", "reverse": False},
        {"id": 49, "question": "您容易感到害怕或受到惊吓吗？", "reverse": False},
        {"id": 50, "question": "您胁肋部或乳房胀痛吗？", "reverse": False},
        {"id": 51, "question": "您无缘无故叹气吗？", "reverse": False},
        {"id": 52, "question": "您咽喉部有异物感，且吐之不出、咽之不下吗？", "reverse": False},
    ],
    "特禀质": [
        {"id": 53, "question": "您没有感冒时也会打喷嚏吗？", "reverse": False},
        {"id": 54, "question": "您没有感冒时也会鼻塞、流鼻涕吗？", "reverse": False},
        {"id": 55, "question": "您有因季节变化、温度变化或异味等原因而咳喘的现象吗？", "reverse": False},
        {"id": 56, "question": "您容易过敏（对药物、食物、气味、花粉或在季节交替、气候变化时）吗？", "reverse": False},
        {"id": 57, "question": "您的皮肤容易起荨麻疹（风团、风疹块、风疙瘩）吗？", "reverse": False},
        {"id": 58, "question": "您的皮肤因过敏出现过紫癜（紫红色瘀点、瘀斑）吗？", "reverse": False},
        {"id": 59, "question": "您的皮肤一抓就红，并出现抓痕吗？", "reverse": False},
    ],
}

OPTION_SCORES = {
    "没有": 1,
    "很少": 2,
    "有时": 3,
    "经常": 4,
    "总是": 5,
}


class ConstitutionAssessment:
    """中医体质辨识评估器

    基于国家标准《中医体质分类与判定》(ZYYXH/T157-2009)，
    通过60道题目评估9种体质类型。
    """

    def __init__(self):
        self.questions = CONSTITUTION_QUESTIONS
        self.option_scores = OPTION_SCORES

    def get_all_questions(self) -> List[Dict[str, Any]]:
        """获取所有体质辨识题目（扁平化列表）"""
        all_questions = []
        for constitution, qs in self.questions.items():
            for q in qs:
                all_questions.append({
                    "id": q["id"],
                    "constitution": constitution,
                    "question": q["question"],
                    "options": list(self.option_scores.keys()),
                })
        return all_questions

    def get_questions_by_constitution(self, constitution: str) -> List[Dict[str, Any]]:
        """获取指定体质的题目"""
        return self.questions.get(constitution, [])

    def calculate_score(self, answers: Dict[int, str]) -> Dict[str, Any]:
        """计算各体质得分

        Args:
            answers: 题目ID到选项的映射字典

        Returns:
            包含各体质原始分、转化分和判定结果的字典
        """
        results = {}
        for constitution, qs in self.questions.items():
            valid_answers = []
            for q in qs:
                qid = q["id"]
                if qid in answers and answers[qid] in self.option_scores:
                    score = self.option_scores[answers[qid]]
                    if q.get("reverse"):
                        score = 6 - score
                    valid_answers.append(score)

            if not valid_answers:
                results[constitution] = {
                    "raw_score": 0,
                    "converted_score": 0,
                    "answered_count": 0,
                    "total_count": len(qs),
                    "judgment": "无法判定",
                }
                continue

            raw_score = sum(valid_answers)
            converted_score = round(
                (raw_score - len(valid_answers)) / (len(valid_answers) * 4) * 100,
                1,
            )

            if converted_score >= 60:
                judgment = "是"
            elif converted_score >= 50:
                judgment = "倾向是"
            elif converted_score >= 40:
                judgment = "倾向否"
            else:
                judgment = "否"

            results[constitution] = {
                "raw_score": raw_score,
                "converted_score": converted_score,
                "answered_count": len(valid_answers),
                "total_count": len(qs),
                "judgment": judgment,
            }

        primary = self._determine_primary_constitution(results)
        return {
            "scores": results,
            "primary_constitution": primary,
            "summary": self._generate_summary(results, primary),
        }

    def _determine_primary_constitution(self, results: Dict[str, Any]) -> str:
        """确定主要体质类型

        平和质为默认，若有偏颇体质得分>=60则为主要体质。
        """
        biased = []
        for constitution, data in results.items():
            if constitution != "平和质" and data["converted_score"] >= 60:
                biased.append((constitution, data["converted_score"]))

        if biased:
            biased.sort(key=lambda x: x[1], reverse=True)
            return biased[0][0]

        pinghe_score = results.get("平和质", {}).get("converted_score", 0)
        if pinghe_score >= 60:
            return "平和质"

        if biased:
            return biased[0][0]

        return "平和质"

    def _generate_summary(self, results: Dict[str, Any], primary: str) -> str:
        """生成体质评估摘要"""
        parts = [f"您的主要体质类型为：{primary}。"]

        biased_yes = [c for c, d in results.items() if c != "平和质" and d["judgment"] == "是"]
        if biased_yes:
            parts.append(f"同时存在以下偏颇体质：{'、'.join(biased_yes)}。")

        biased_tendency = [c for c, d in results.items() if d["judgment"] == "倾向是"]
        if biased_tendency:
            parts.append(f"以下体质有倾向：{'、'.join(biased_tendency)}。")

        parts.append("建议根据体质类型进行针对性调理，具体请参考体质调理建议。")
        return "".join(parts)
