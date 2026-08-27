"""养生健康茶饮语料库生成器。

基于药食同源食材与中医配伍，生成覆盖全国 8 大地区 × 4 时令的养生茶饮库。
目标：每个（地区 × 时令）组合 ≥ 18 道茶饮，含完整制作方法，
且覆盖全部核心症状与九种体质，供「每日一茶、周内不重样」推荐使用。

运行：python3 -m corpus.gen_health_teas
输出：corpus/health_teas.json（固定随机种子，可复现）
"""

from __future__ import annotations

import json
import os
import random

OUTPUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "health_teas.json")

REGIONS = ["华北", "东北", "华东", "华中", "华南", "西南", "西北", "港澳台"]
SEASONS = ["春季", "夏季", "秋季", "冬季"]

REGION_ABBR = {"华北": "hb", "东北": "db", "华东": "hd", "华中": "hz",
               "华南": "hn", "西南": "xn", "西北": "xb", "港澳台": "gat"}
SEASON_ABBR = {"春季": "spr", "夏季": "sum", "秋季": "aut", "冬季": "win"}

# 核心症状（推荐引擎按此覆盖）
ALL_SYMPTOMS = ["气虚", "血虚", "阴虚", "阳虚", "脾虚", "湿气重", "湿热", "痰湿",
                "气滞", "血瘀", "肝郁", "失眠", "心悸", "咳嗽", "咽干", "便秘",
                "腹泻", "胃痛", "头痛", "腰膝酸软", "畏寒", "易感冒", "水肿", "视物模糊"]

# 九种体质
CONSTITUTIONS = ["平和质", "气虚质", "阳虚质", "阴虚质", "痰湿质", "湿热质",
                 "血瘀质", "气郁质", "特禀质"]


# ---------- 茶方库 ----------
# seasons: 适饮时令；regions: 特色地区（空=全国通用）；suitable_for: 对症/体质标签
TEA_BANK = [
    # ===== 补气养血类 =====
    {"name": "桂圆红枣茶", "ingredients": ["桂圆肉10克", "红枣6枚", "红糖适量"],
     "method": "桂圆肉与红枣（去核）洗净放入杯中，沸水冲泡，加盖焖10分钟，加红糖调味，可续水2次。",
     "efficacy": "补益心脾、养血安神，改善气血不足、面色萎黄、失眠健忘",
     "suitable_for": ["气虚", "血虚", "失眠", "心悸"], "taboo": ["内有实热者慎用", "糖尿病患者少加糖"],
     "seasons": ["秋季", "冬季"], "regions": [], "nature": "温"},
    {"name": "黄芪党参茶", "ingredients": ["黄芪15克", "党参10克", "红枣3枚"],
     "method": "黄芪、党参、红枣洗净，加清水500毫升大火煮沸转小火煮15分钟，取汁代茶饮。",
     "efficacy": "补中益气、健脾升阳，改善神疲乏力、食欲不振、易感冒",
     "suitable_for": ["气虚", "脾虚", "易感冒", "疲劳乏力"], "taboo": ["感冒发热、阴虚火旺者忌用"],
     "seasons": ["秋季", "冬季"], "regions": ["华北", "西北"], "nature": "温"},
    {"name": "当归红枣茶", "ingredients": ["当归6克", "红枣6枚", "枸杞5克"],
     "method": "当归、红枣、枸杞洗净，沸水冲泡焖15分钟，温热饮用，经后连饮3天为宜。",
     "efficacy": "补血活血、调经止痛，改善血虚头晕、月经不调、面色苍白",
     "suitable_for": ["血虚", "血瘀", "心悸"], "taboo": ["孕妇、月经量过多者忌用"],
     "seasons": ["秋季", "冬季"], "regions": [], "nature": "温"},
    {"name": "西洋参麦冬茶", "ingredients": ["西洋参片3克", "麦冬10克", "五味子3克"],
     "method": "三味洗净放入杯中，沸水冲泡焖15分钟，代茶频饮。",
     "efficacy": "益气养阴、生津润燥，改善气阴两虚、口干乏力、虚烦失眠",
     "suitable_for": ["气虚", "阴虚", "咽干", "失眠"], "taboo": ["脾胃虚寒、泄泻者慎用"],
     "seasons": ["夏季", "秋季"], "regions": ["华东"], "nature": "凉"},
    {"name": "四君子茶", "ingredients": ["党参10克", "白术10克", "茯苓10克", "炙甘草5克"],
     "method": "四味洗净，加清水600毫升煮20分钟，去渣取汁代茶饮。",
     "efficacy": "益气健脾，改善脾胃气虚、食少便溏、四肢乏力",
     "suitable_for": ["气虚", "脾虚", "腹泻"], "taboo": ["实热证者不宜"],
     "seasons": ["春季", "秋季"], "regions": [], "nature": "平"},
    {"name": "红枣姜茶", "ingredients": ["红枣6枚", "生姜3片", "红糖适量"],
     "method": "红枣去核、生姜切片，加清水煮15分钟，加红糖溶化后趁热饮。",
     "efficacy": "温中补血、散寒暖胃，改善胃寒腹痛、手脚冰凉",
     "suitable_for": ["阳虚", "畏寒", "胃痛"], "taboo": ["阴虚火旺、湿热者慎用"],
     "seasons": ["冬季"], "regions": ["华北", "西北"], "nature": "温"},
    {"name": "桑葚枸杞茶", "ingredients": ["桑葚干10克", "枸杞10克"],
     "method": "桑葚、枸杞洗净放入杯中，沸水冲泡焖10分钟，可反复冲泡。",
     "efficacy": "滋补肝肾、养血明目，改善头晕目眩、腰膝酸软、须发早白",
     "suitable_for": ["血虚", "阴虚", "腰膝酸软", "视物模糊"], "taboo": ["脾虚便溏者少食"],
     "seasons": ["春季", "秋季"], "regions": [], "nature": "平"},
    {"name": "黑芝麻核桃茶", "ingredients": ["黑芝麻10克", "核桃仁10克", "蜂蜜适量"],
     "method": "黑芝麻、核桃仁小火炒香研碎，沸水冲泡，稍温加蜂蜜搅匀饮用。",
     "efficacy": "补肾益精、润肠通便，改善腰膝酸软、须发早白、便秘",
     "suitable_for": ["肾虚", "腰膝酸软", "便秘", "阳虚"], "taboo": ["腹泻便溏者慎用"],
     "seasons": ["秋季", "冬季"], "regions": [], "nature": "温"},
    {"name": "桂圆枸杞茶", "ingredients": ["桂圆肉10克", "枸杞10克", "红枣3枚"],
     "method": "三味洗净放入杯中，沸水冲泡焖15分钟，代茶饮。",
     "efficacy": "养血安神、滋补肝肾，改善气血不足、视物昏花、失眠",
     "suitable_for": ["血虚", "失眠", "视物模糊", "心悸"], "taboo": ["湿热重者慎用"],
     "seasons": ["秋季", "冬季"], "regions": [], "nature": "温"},
    {"name": "红枣枸杞茶", "ingredients": ["红枣6枚", "枸杞10克"],
     "method": "红枣去核与枸杞洗净，沸水冲泡焖10分钟即可，可加少量冰糖。",
     "efficacy": "补血养肝、益精明目，日常调养气血、缓解眼疲劳",
     "suitable_for": ["血虚", "视物模糊", "气虚"], "taboo": ["湿热内蕴者少饮"],
     "seasons": ["春季", "秋季"], "regions": [], "nature": "平"},

    # ===== 清热泻火类 =====
    {"name": "菊花决明子茶", "ingredients": ["菊花5克", "决明子10克"],
     "method": "决明子小火炒香，与菊花一同放入杯中，沸水冲泡焖10分钟，代茶饮。",
     "efficacy": "清肝明目、润肠通便，改善目赤肿痛、视物模糊、肝火旺",
     "suitable_for": ["肝郁", "视物模糊", "便秘", "头痛"], "taboo": ["脾胃虚寒、低血压者慎用"],
     "seasons": ["春季", "夏季"], "regions": [], "nature": "凉"},
    {"name": "金银花甘草茶", "ingredients": ["金银花10克", "甘草5克"],
     "method": "金银花、甘草洗净，沸水冲泡焖10分钟，代茶频饮。",
     "efficacy": "清热解毒、利咽消肿，改善咽喉肿痛、风热感冒、口干",
     "suitable_for": ["咽干", "易感冒", "咳嗽"], "taboo": ["脾胃虚寒者慎用"],
     "seasons": ["夏季"], "regions": [], "nature": "寒"},
    {"name": "夏枯草茶", "ingredients": ["夏枯草10克", "冰糖适量"],
     "method": "夏枯草洗净，加清水500毫升煮10分钟，加冰糖溶化后饮。",
     "efficacy": "清肝泻火、散结消肿，改善肝火头痛、目赤、颈淋巴结肿",
     "suitable_for": ["肝郁", "头痛", "咽干"], "taboo": ["脾胃虚寒者慎用"],
     "seasons": ["夏季"], "regions": ["华南", "港澳台"], "nature": "寒"},
    {"name": "罗汉果茶", "ingredients": ["罗汉果半个"],
     "method": "罗汉果掰碎放入杯中，沸水冲泡焖10分钟，味甜可续水多次。",
     "efficacy": "清热润肺、利咽开音，改善咽干声哑、肺热咳嗽",
     "suitable_for": ["咽干", "咳嗽", "便秘"], "taboo": ["脾胃虚寒者少饮"],
     "seasons": ["秋季"], "regions": [], "nature": "凉"},
    {"name": "胖大海茶", "ingredients": ["胖大海2枚", "冰糖适量"],
     "method": "胖大海洗净放入杯中，沸水冲泡，加盖焖15分钟至胀大，代茶慢饮。",
     "efficacy": "清热润肺、利咽解毒，改善声音嘶哑、咽喉干痛",
     "suitable_for": ["咽干", "咳嗽"], "taboo": ["脾胃虚寒、便溏者忌用"],
     "seasons": ["秋季"], "regions": [], "nature": "寒"},
    {"name": "桑叶菊花茶", "ingredients": ["桑叶5克", "菊花5克", "薄荷3克"],
     "method": "三味洗净，沸水冲泡焖8分钟，代茶饮，可加蜂蜜。",
     "efficacy": "疏风清热、清肝明目，改善风热感冒、目赤、头昏",
     "suitable_for": ["头痛", "肝郁", "易感冒"], "taboo": ["风寒感冒者不宜"],
     "seasons": ["春季", "夏季"], "regions": [], "nature": "凉"},
    {"name": "竹叶茶", "ingredients": ["淡竹叶10克", "甘草3克"],
     "method": "淡竹叶、甘草洗净，沸水冲泡焖10分钟，代茶频饮。",
     "efficacy": "清热除烦、利尿通淋，改善心烦失眠、小便短赤、口舌生疮",
     "suitable_for": ["失眠", "湿热", "水肿"], "taboo": ["脾胃虚寒者慎用"],
     "seasons": ["夏季"], "regions": ["华东"], "nature": "寒"},
    {"name": "绿豆薏米茶", "ingredients": ["绿豆30克", "薏米30克", "冰糖适量"],
     "method": "绿豆、薏米淘洗，加清水煮至开花，取汤加冰糖代茶饮。",
     "efficacy": "清热解毒、健脾利湿，改善湿热体质、暑热心烦",
     "suitable_for": ["湿热", "痰湿", "湿气重"], "taboo": ["脾胃虚寒、孕妇慎用"],
     "seasons": ["夏季"], "regions": [], "nature": "凉"},
    {"name": "莲子心茶", "ingredients": ["莲子心3克", "甘草2克"],
     "method": "莲子心、甘草放入杯中，沸水冲泡焖10分钟，代茶饮。",
     "efficacy": "清心安神、涩精止血，改善心烦失眠、口舌生疮、遗精",
     "suitable_for": ["失眠", "心悸"], "taboo": ["脾胃虚寒者慎用"],
     "seasons": ["夏季"], "regions": [], "nature": "寒"},
    {"name": "决明子枸杞茶", "ingredients": ["决明子10克", "枸杞10克"],
     "method": "决明子炒香与枸杞同放杯中，沸水冲泡焖10分钟，代茶饮。",
     "efficacy": "清肝益肾、明目降脂，改善目涩、便秘、血压血脂偏高",
     "suitable_for": ["视物模糊", "便秘", "肝郁"], "taboo": ["脾胃虚寒者慎用"],
     "seasons": ["春季", "秋季"], "regions": [], "nature": "平"},

    # ===== 祛湿健脾类 =====
    {"name": "陈皮茯苓茶", "ingredients": ["陈皮5克", "茯苓10克"],
     "method": "陈皮撕小块与茯苓洗净，沸水冲泡焖15分钟，代茶饮。",
     "efficacy": "理气健脾、燥湿化痰，改善脘腹胀满、痰多、食欲不振",
     "suitable_for": ["脾虚", "痰湿", "湿气重", "胃痛"], "taboo": ["阴虚燥咳者慎用"],
     "seasons": ["春季", "夏季"], "regions": [], "nature": "温"},
    {"name": "薏米赤小豆茶", "ingredients": ["薏米20克", "赤小豆20克"],
     "method": "薏米、赤小豆提前泡2小时，加清水煮40分钟，取汤代茶饮。",
     "efficacy": "健脾祛湿、利水消肿，改善湿气重、水肿、痰湿体质",
     "suitable_for": ["湿气重", "痰湿", "湿热", "水肿"], "taboo": ["孕妇、经期慎用"],
     "seasons": ["夏季"], "regions": [], "nature": "平"},
    {"name": "荷叶山楂茶", "ingredients": ["荷叶5克", "山楂10克"],
     "method": "荷叶撕碎、山楂切片，沸水冲泡焖15分钟，代茶饮。",
     "efficacy": "消暑化浊、消食降脂，改善肥胖、高血脂、食欲不振",
     "suitable_for": ["痰湿", "湿热", "便秘", "高血脂"], "taboo": ["胃酸过多、孕妇慎用"],
     "seasons": ["夏季", "秋季"], "regions": [], "nature": "平"},
    {"name": "玉米须茶", "ingredients": ["玉米须15克"],
     "method": "玉米须洗净，加清水500毫升煮15分钟，取汁代茶饮。",
     "efficacy": "利水消肿、清肝利胆，改善水肿、小便不利、血压偏高",
     "suitable_for": ["水肿", "湿热"], "taboo": ["低血糖者慎饮"],
     "seasons": ["夏季"], "regions": [], "nature": "平"},
    {"name": "冬瓜皮茶", "ingredients": ["冬瓜皮20克", "赤小豆15克"],
     "method": "冬瓜皮洗净切丝，与赤小豆同煮30分钟，取汤代茶饮。",
     "efficacy": "利水消肿、清热解暑，改善水肿胀满、小便不利",
     "suitable_for": ["水肿", "湿热"], "taboo": ["脾胃虚寒者慎用"],
     "seasons": ["夏季"], "regions": ["华南"], "nature": "凉"},
    {"name": "茯苓山药茶", "ingredients": ["茯苓10克", "山药15克", "薏米15克"],
     "method": "三味洗净，加清水600毫升煮25分钟，取汤代茶饮。",
     "efficacy": "健脾祛湿、益胃止泻，改善脾虚湿盛、食少便溏、乏力",
     "suitable_for": ["脾虚", "湿气重", "腹泻"], "taboo": ["腹胀气滞者少饮"],
     "seasons": ["春季", "秋季"], "regions": [], "nature": "平"},
    {"name": "藿香佩兰茶", "ingredients": ["藿香5克", "佩兰5克"],
     "method": "藿香、佩兰洗净，沸水冲泡焖10分钟，代茶频饮。",
     "efficacy": "芳香化湿、和中止呕，改善暑湿困倦、脘痞呕恶、口中黏腻",
     "suitable_for": ["湿气重", "痰湿", "胃痛"], "taboo": ["阴虚血燥者慎用"],
     "seasons": ["夏季"], "regions": [], "nature": "温"},
    {"name": "生姜大枣茶", "ingredients": ["生姜3片", "大枣6枚"],
     "method": "生姜切片、大枣去核，加清水煮15分钟，趁热代茶饮。",
     "efficacy": "温中散寒、和胃止呕，改善胃寒、怕冷、感冒初起",
     "suitable_for": ["阳虚", "畏寒", "胃痛", "易感冒"], "taboo": ["湿热内盛者慎用"],
     "seasons": ["冬季"], "regions": [], "nature": "温"},
    {"name": "陈皮生姜茶", "ingredients": ["陈皮5克", "生姜3片", "红糖适量"],
     "method": "陈皮、生姜加清水煮10分钟，加红糖溶化后趁热饮。",
     "efficacy": "温中化痰、行气止呕，改善寒痰咳嗽、恶心呕吐、腹胀",
     "suitable_for": ["痰湿", "胃痛", "咳嗽"], "taboo": ["内热者慎用"],
     "seasons": ["冬季"], "regions": [], "nature": "温"},

    # ===== 润肺止咳类 =====
    {"name": "百合麦冬茶", "ingredients": ["百合10克", "麦冬10克"],
     "method": "百合、麦冬洗净，加清水500毫升煮15分钟，取汤代茶饮。",
     "efficacy": "养阴润肺、清心安神，改善干咳少痰、口干、虚烦失眠",
     "suitable_for": ["阴虚", "咳嗽", "咽干", "失眠"], "taboo": ["风寒咳嗽、痰多清稀者慎用"],
     "seasons": ["秋季", "冬季"], "regions": [], "nature": "凉"},
    {"name": "川贝雪梨茶", "ingredients": ["川贝母粉3克", "雪梨1个", "冰糖适量"],
     "method": "雪梨去皮切块，加川贝母粉与清水煮20分钟，加冰糖溶化后连汤带梨食用。",
     "efficacy": "润肺止咳、清热化痰，改善肺热燥咳、干咳无痰",
     "suitable_for": ["咳嗽", "咽干", "阴虚"], "taboo": ["风寒咳嗽、脾胃虚寒者慎用"],
     "seasons": ["秋季", "冬季"], "regions": [], "nature": "凉"},
    {"name": "罗汉果陈皮茶", "ingredients": ["罗汉果半个", "陈皮5克"],
     "method": "罗汉果掰碎与陈皮同放杯中，沸水冲泡焖15分钟，代茶饮。",
     "efficacy": "清热润肺、理气化痰，改善痰多咳嗽、咽喉不利",
     "suitable_for": ["咳嗽", "痰湿", "咽干"], "taboo": ["脾胃虚寒者少饮"],
     "seasons": ["秋季", "冬季"], "regions": [], "nature": "凉"},
    {"name": "枇杷叶茶", "ingredients": ["枇杷叶10克", "蜂蜜适量"],
     "method": "枇杷叶刷去绒毛、切丝，加清水煮15分钟，滤渣后稍温加蜂蜜饮。",
     "efficacy": "清肺止咳、降逆止呕，改善肺热咳嗽、气逆喘促",
     "suitable_for": ["咳嗽"], "taboo": ["胃寒呕逆者慎用"],
     "seasons": ["秋季"], "regions": ["华东"], "nature": "凉"},
    {"name": "玉竹沙参茶", "ingredients": ["玉竹10克", "沙参10克", "麦冬5克"],
     "method": "三味洗净，加清水500毫升煮20分钟，取汤代茶饮。",
     "efficacy": "养阴润燥、生津止渴，改善口干舌燥、干咳少痰、皮肤干燥",
     "suitable_for": ["阴虚", "咽干", "咳嗽"], "taboo": ["风寒咳嗽、脾虚便溏者慎用"],
     "seasons": ["秋季"], "regions": ["华东", "华南"], "nature": "凉"},
    {"name": "桔梗甘草茶", "ingredients": ["桔梗5克", "甘草5克"],
     "method": "桔梗、甘草洗净，沸水冲泡焖10分钟，代茶频饮。",
     "efficacy": "宣肺利咽、祛痰止咳，改善咽喉肿痛、咳嗽痰多",
     "suitable_for": ["咽干", "咳嗽"], "taboo": ["阴虚久咳者慎用"],
     "seasons": ["秋季"], "regions": [], "nature": "平"},
    {"name": "蜂蜜柚子茶", "ingredients": ["柚子皮10克", "蜂蜜适量"],
     "method": "柚子皮盐搓洗净切丝，加清水煮10分钟，滤汁稍温拌蜂蜜饮用。",
     "efficacy": "理气化痰、润肺清肠，改善咳嗽痰多、口臭、便秘",
     "suitable_for": ["咳嗽", "痰湿", "便秘"], "taboo": ["糖尿病患者少饮"],
     "seasons": ["秋季", "冬季"], "regions": [], "nature": "平"},
    {"name": "麦冬胖大海茶", "ingredients": ["麦冬10克", "胖大海2枚"],
     "method": "麦冬、胖大海同放杯中，沸水冲泡焖15分钟，代茶慢饮。",
     "efficacy": "养阴生津、利咽开音，改善声音嘶哑、咽喉干痛、口干",
     "suitable_for": ["咽干", "咳嗽", "阴虚"], "taboo": ["脾胃虚寒、便溏者慎用"],
     "seasons": ["秋季"], "regions": [], "nature": "凉"},

    # ===== 安神助眠类 =====
    {"name": "酸枣仁茶", "ingredients": ["酸枣仁15克", "茯苓10克", "甘草3克"],
     "method": "酸枣仁炒香捣碎，与茯苓、甘草加清水煮20分钟，睡前1小时温饮。",
     "efficacy": "养心安神、敛汗助眠，改善虚烦不眠、心悸盗汗",
     "suitable_for": ["失眠", "心悸", "阴虚"], "taboo": ["实邪郁火者慎用"],
     "seasons": ["秋季", "冬季"], "regions": [], "nature": "平"},
    {"name": "百合莲子茶", "ingredients": ["百合10克", "莲子10克", "龙眼肉5克"],
     "method": "百合、莲子泡发，与龙眼肉加清水煮30分钟，取汤代茶饮。",
     "efficacy": "清心安神、健脾养心，改善心烦失眠、多梦健忘",
     "suitable_for": ["失眠", "心悸", "脾虚"], "taboo": ["腹胀便溏者少饮"],
     "seasons": ["秋季"], "regions": [], "nature": "平"},
    {"name": "玫瑰花茶", "ingredients": ["玫瑰花5克", "冰糖适量"],
     "method": "干玫瑰花放入杯中，沸水冲泡焖8分钟，加冰糖调味，可续水。",
     "efficacy": "疏肝解郁、活血调经，改善肝郁气滞、情绪低落、胸胁胀痛",
     "suitable_for": ["肝郁", "气滞", "血瘀"], "taboo": ["孕妇、经期量多者慎用"],
     "seasons": ["春季"], "regions": [], "nature": "温"},
    {"name": "桂圆五味子茶", "ingredients": ["桂圆肉10克", "五味子5克", "酸枣仁10克"],
     "method": "三味洗净加清水煮20分钟，取汁代茶饮，睡前饮用尤佳。",
     "efficacy": "补心安神、生津敛汗，改善心血不足、失眠健忘、盗汗",
     "suitable_for": ["失眠", "血虚", "心悸"], "taboo": ["外感发热者慎用"],
     "seasons": ["冬季"], "regions": [], "nature": "温"},
    {"name": "甘麦大枣茶", "ingredients": ["浮小麦30克", "甘草10克", "大枣10枚"],
     "method": "浮小麦、甘草、大枣（去核）加清水煮30分钟，取汤代茶饮。",
     "efficacy": "养心安神、和中缓急，改善脏躁、失眠、烦躁不安",
     "suitable_for": ["失眠", "心悸", "肝郁"], "taboo": ["腹胀者少饮"],
     "seasons": ["春季", "秋季"], "regions": [], "nature": "平"},
    {"name": "合欢皮茶", "ingredients": ["合欢皮10克", "红枣3枚"],
     "method": "合欢皮、红枣洗净，沸水冲泡焖15分钟，代茶饮。",
     "efficacy": "解郁安神、活血消肿，改善忧郁失眠、健忘",
     "suitable_for": ["失眠", "肝郁", "心悸"], "taboo": ["孕妇慎用"],
     "seasons": ["春季"], "regions": [], "nature": "平"},
    {"name": "夜交藤茶", "ingredients": ["夜交藤15克", "红枣5枚"],
     "method": "夜交藤、红枣加清水煮20分钟，取汁代茶饮，睡前温饮。",
     "efficacy": "养心安神、祛风通络，改善失眠多梦、肢体酸痛",
     "suitable_for": ["失眠"], "taboo": ["无"],
     "seasons": ["秋季"], "regions": [], "nature": "平"},

    # ===== 疏肝解郁类 =====
    {"name": "茉莉花茶", "ingredients": ["茉莉花5克"],
     "method": "茉莉花放入杯中，沸水冲泡焖5分钟，可加冰糖，香气清雅。",
     "efficacy": "理气开郁、辟秽和中，改善肝郁气滞、胸腹胀闷、心情烦闷",
     "suitable_for": ["肝郁", "气滞"], "taboo": ["无"],
     "seasons": ["春季"], "regions": ["华东"], "nature": "温"},
    {"name": "薄荷茶", "ingredients": ["薄荷5克", "冰糖适量"],
     "method": "鲜薄荷或干薄荷放入杯中，沸水冲泡焖5分钟，加冰糖饮用。",
     "efficacy": "疏风散热、清利头目，改善头痛目赤、咽喉肿痛、心情烦闷",
     "suitable_for": ["头痛", "肝郁", "咽干"], "taboo": ["体虚多汗者不宜"],
     "seasons": ["夏季"], "regions": [], "nature": "凉"},
    {"name": "陈皮玫瑰茶", "ingredients": ["陈皮5克", "玫瑰花5克", "枸杞5克"],
     "method": "三味放入杯中，沸水冲泡焖10分钟，代茶饮。",
     "efficacy": "疏肝理气、和胃消食，改善肝胃不和、脘腹胀满、情绪不畅",
     "suitable_for": ["肝郁", "气滞", "胃痛"], "taboo": ["孕妇慎用"],
     "seasons": ["春季"], "regions": [], "nature": "温"},
    {"name": "佛手茶", "ingredients": ["佛手10克", "陈皮3克"],
     "method": "佛手、陈皮洗净切片，沸水冲泡焖15分钟，代茶饮。",
     "efficacy": "疏肝理气、和胃止痛，改善肝胃气痛、胸胁胀满、食欲不振",
     "suitable_for": ["肝郁", "气滞", "胃痛"], "taboo": ["阴虚血燥者慎用"],
     "seasons": ["春季", "秋季"], "regions": ["华南"], "nature": "温"},
    {"name": "菊花枸杞茶", "ingredients": ["菊花5克", "枸杞10克"],
     "method": "菊花、枸杞放入杯中，沸水冲泡焖10分钟，代茶饮。",
     "efficacy": "清肝明目、滋补肝肾，改善目赤干涩、视物模糊、用眼过度",
     "suitable_for": ["肝郁", "视物模糊", "阴虚"], "taboo": ["脾胃虚寒者少饮"],
     "seasons": ["春季", "秋季"], "regions": [], "nature": "平"},
    {"name": "绿萼梅茶", "ingredients": ["绿萼梅5克", "冰糖适量"],
     "method": "绿萼梅放入杯中，沸水冲泡焖8分钟，代茶饮。",
     "efficacy": "疏肝解郁、理气和胃，改善胸闷胁胀、脘痞嗳气、情志不舒",
     "suitable_for": ["肝郁", "气滞"], "taboo": ["无"],
     "seasons": ["春季"], "regions": ["华东"], "nature": "平"},

    # ===== 补肾益精类 =====
    {"name": "枸杞桑葚茶", "ingredients": ["枸杞10克", "桑葚干10克", "菊花3克"],
     "method": "三味放入杯中，沸水冲泡焖10分钟，代茶饮。",
     "efficacy": "滋补肝肾、养血明目，改善腰膝酸软、头晕目眩、视物昏花",
     "suitable_for": ["腰膝酸软", "视物模糊", "阴虚", "血虚"], "taboo": ["脾虚便溏者少饮"],
     "seasons": ["春季", "秋季"], "regions": [], "nature": "平"},
    {"name": "核桃黑芝麻茶", "ingredients": ["核桃仁15克", "黑芝麻10克", "红糖适量"],
     "method": "核桃仁、黑芝麻炒香研末，沸水冲调，加红糖搅匀温饮。",
     "efficacy": "补肾填精、乌发润肠，改善腰膝酸软、须发早白、便秘",
     "suitable_for": ["腰膝酸软", "便秘", "阳虚"], "taboo": ["便溏腹泻者慎用"],
     "seasons": ["冬季"], "regions": ["华北", "西北"], "nature": "温"},
    {"name": "杜仲茶", "ingredients": ["杜仲10克", "续断5克", "红枣3枚"],
     "method": "杜仲、续断、红枣加清水煮20分钟，取汁代茶饮。",
     "efficacy": "补肝肾、强筋骨，改善腰膝酸软、筋骨无力、畏寒怕冷",
     "suitable_for": ["腰膝酸软", "阳虚", "畏寒"], "taboo": ["阴虚火旺者慎用"],
     "seasons": ["冬季"], "regions": [], "nature": "温"},
    {"name": "女贞子枸杞茶", "ingredients": ["女贞子10克", "枸杞10克", "桑葚5克"],
     "method": "三味洗净，沸水冲泡焖15分钟，代茶饮。",
     "efficacy": "滋补肝肾、明目乌发，改善头晕目眩、腰酸、视物模糊",
     "suitable_for": ["腰膝酸软", "视物模糊", "阴虚"], "taboo": ["脾胃虚寒泄泻者慎用"],
     "seasons": ["秋季"], "regions": [], "nature": "平"},
    {"name": "菟丝子茶", "ingredients": ["菟丝子10克", "枸杞10克", "山药10克"],
     "method": "菟丝子炒后捣碎，与枸杞、山药加清水煮20分钟，取汤代茶饮。",
     "efficacy": "补肾益精、养肝明目，改善腰膝酸软、阳痿遗精、尿频",
     "suitable_for": ["腰膝酸软", "阳虚", "畏寒"], "taboo": ["阴虚火旺者慎用"],
     "seasons": ["冬季"], "regions": [], "nature": "温"},
    {"name": "覆盆子茶", "ingredients": ["覆盆子10克", "枸杞10克", "红枣3枚"],
     "method": "三味洗净，沸水冲泡焖15分钟，代茶饮。",
     "efficacy": "益肾固精、缩尿明目，改善遗精滑精、夜尿频多、视物模糊",
     "suitable_for": ["腰膝酸软", "阳虚", "视物模糊"], "taboo": ["小便不利者慎用"],
     "seasons": ["秋季", "冬季"], "regions": [], "nature": "温"},

    # ===== 消食导滞类 =====
    {"name": "山楂麦芽茶", "ingredients": ["山楂10克", "炒麦芽10克", "陈皮3克"],
     "method": "三味洗净，加清水500毫升煮15分钟，取汁代茶饮。",
     "efficacy": "消食化积、健脾开胃，改善肉食积滞、脘腹胀满、食欲不振",
     "suitable_for": ["胃痛", "脾虚", "便秘"], "taboo": ["孕妇、胃酸过多者慎用"],
     "seasons": ["春季", "秋季"], "regions": [], "nature": "平"},
    {"name": "陈皮山楂茶", "ingredients": ["陈皮5克", "山楂10克", "甘草3克"],
     "method": "三味洗净，加清水煮15分钟，取汁代茶饮。",
     "efficacy": "理气消食、化痰和胃，改善食积腹胀、嗳气吞酸、血脂偏高",
     "suitable_for": ["胃痛", "痰湿", "高血脂"], "taboo": ["孕妇慎用"],
     "seasons": ["秋季"], "regions": [], "nature": "温"},
    {"name": "大麦茶", "ingredients": ["大麦30克"],
     "method": "大麦炒至焦黄，加清水煮15分钟，或沸水冲泡焖10分钟，代茶饮。",
     "efficacy": "健脾消食、除热止渴，改善食欲不振、消化不良、口渴",
     "suitable_for": ["脾虚", "胃痛"], "taboo": ["无"],
     "seasons": ["夏季"], "regions": ["华北"], "nature": "平"},
    {"name": "莱菔子茶", "ingredients": ["莱菔子10克", "陈皮3克"],
     "method": "莱菔子炒香捣碎，与陈皮加清水煮15分钟，取汁代茶饮。",
     "efficacy": "消食除胀、降气化痰，改善食积胀满、嗳气、痰多",
     "suitable_for": ["胃痛", "痰湿"], "taboo": ["气虚体弱者慎用"],
     "seasons": ["春季"], "regions": [], "nature": "温"},
    {"name": "谷芽麦芽茶", "ingredients": ["炒谷芽10克", "炒麦芽10克"],
     "method": "谷芽、麦芽加清水煮15分钟，取汁代茶饮。",
     "efficacy": "消食健胃、和中下气，改善米面薯芋食滞、脘腹胀满",
     "suitable_for": ["胃痛", "脾虚"], "taboo": ["哺乳期妇女慎用"],
     "seasons": ["春季"], "regions": [], "nature": "平"},

    # ===== 活血化瘀类 =====
    {"name": "玫瑰山楂茶", "ingredients": ["玫瑰花5克", "山楂10克", "红糖适量"],
     "method": "山楂切片与玫瑰花加清水煮10分钟，加红糖溶化后代茶饮。",
     "efficacy": "活血化瘀、疏肝理气，改善气滞血瘀、经行腹痛、面色晦暗",
     "suitable_for": ["血瘀", "肝郁", "血虚"], "taboo": ["孕妇、月经过多者忌用"],
     "seasons": ["春季", "秋季"], "regions": [], "nature": "温"},
    {"name": "丹参茶", "ingredients": ["丹参10克", "山楂5克"],
     "method": "丹参、山楂切片，加清水煮20分钟，取汁代茶饮。",
     "efficacy": "活血祛瘀、通经止痛，改善血瘀诸痛、胸闷心悸",
     "suitable_for": ["血瘀", "心悸"], "taboo": ["孕妇、出血者忌用"],
     "seasons": ["春季", "秋季"], "regions": [], "nature": "微寒"},
    {"name": "三七花茶", "ingredients": ["三七花3克", "冰糖适量"],
     "method": "三七花放入杯中，沸水冲泡焖10分钟，加冰糖代茶饮。",
     "efficacy": "清热平肝、活血化瘀，改善肝火上炎、头晕目赤、咽喉肿痛",
     "suitable_for": ["血瘀", "头痛", "咽干"], "taboo": ["孕妇、经期量多者慎用"],
     "seasons": ["夏季"], "regions": ["西南"], "nature": "凉"},
    {"name": "益母草茶", "ingredients": ["益母草10克", "红糖适量"],
     "method": "益母草加清水煮15分钟，滤渣加红糖溶化，经前连饮3天。",
     "efficacy": "活血调经、利水消肿，改善月经不调、痛经、产后瘀阻",
     "suitable_for": ["血瘀", "水肿"], "taboo": ["孕妇忌用"],
     "seasons": ["夏季"], "regions": [], "nature": "微寒"},

    # ===== 解表散寒类 =====
    {"name": "生姜红糖茶", "ingredients": ["生姜4片", "红糖15克"],
     "method": "生姜切片加清水煮10分钟，加红糖溶化后趁热顿服，可覆被取微汗。",
     "efficacy": "发汗解表、温中止呕，改善风寒感冒初起、畏寒、胃寒呕逆",
     "suitable_for": ["畏寒", "易感冒", "胃痛"], "taboo": ["风热感冒者不宜"],
     "seasons": ["冬季"], "regions": [], "nature": "温"},
    {"name": "紫苏叶茶", "ingredients": ["紫苏叶5克", "生姜3片", "红糖适量"],
     "method": "紫苏叶、生姜加清水煮10分钟，加红糖溶化后热饮。",
     "efficacy": "解表散寒、行气和胃，改善风寒感冒、恶心呕吐、胸闷",
     "suitable_for": ["易感冒", "胃痛"], "taboo": ["风热感冒、温病者不宜"],
     "seasons": ["冬季"], "regions": [], "nature": "温"},
    {"name": "葱白姜茶", "ingredients": ["葱白3段", "生姜3片", "红糖适量"],
     "method": "葱白、生姜加清水煮10分钟，加红糖溶化后趁热饮。",
     "efficacy": "发汗解表、散寒通阳，改善风寒感冒、头痛鼻塞",
     "suitable_for": ["易感冒", "头痛", "畏寒"], "taboo": ["风热感冒者不宜"],
     "seasons": ["冬季"], "regions": [], "nature": "温"},
    {"name": "桂皮红枣茶", "ingredients": ["桂皮3克", "红枣6枚", "生姜2片"],
     "method": "桂皮、红枣、生姜加清水煮15分钟，取汁趁热饮。",
     "efficacy": "温中散寒、暖胃止痛，改善胃寒腹痛、四肢不温、痛经",
     "suitable_for": ["畏寒", "阳虚", "胃痛"], "taboo": ["内热、孕妇慎用"],
     "seasons": ["冬季"], "regions": [], "nature": "温"},

    # ===== 生津止渴类 =====
    {"name": "乌梅甘草茶", "ingredients": ["乌梅3枚", "甘草5克", "冰糖适量"],
     "method": "乌梅、甘草加清水煮15分钟，滤渣加冰糖，放凉或冰镇后饮。",
     "efficacy": "生津止渴、敛肺涩肠，改善口干舌燥、久咳、便溏",
     "suitable_for": ["咽干", "便秘", "咳嗽"], "taboo": ["外感初起、胃酸过多者慎用"],
     "seasons": ["夏季"], "regions": [], "nature": "平"},
    {"name": "酸梅汤", "ingredients": ["乌梅5枚", "山楂15克", "甘草5克", "冰糖适量"],
     "method": "乌梅、山楂、甘草加清水1000毫升煮30分钟，滤渣加冰糖，冰镇风味更佳。",
     "efficacy": "生津止渴、消食开胃，改善暑热口渴、食欲不振、油腻积滞",
     "suitable_for": ["咽干", "胃痛", "便秘"], "taboo": ["胃酸过多、孕妇慎用"],
     "seasons": ["夏季"], "regions": ["华北"], "nature": "平"},
    {"name": "柠檬蜂蜜茶", "ingredients": ["柠檬2片", "蜂蜜适量"],
     "method": "柠檬片放入杯中，温水冲泡，稍温加蜂蜜搅匀饮用。",
     "efficacy": "生津止渴、和胃安胎，改善口干咽燥、咽痒咳嗽",
     "suitable_for": ["咽干", "咳嗽"], "taboo": ["糖尿病患者少饮"],
     "seasons": ["夏季", "秋季"], "regions": [], "nature": "平"},
    {"name": "石斛麦冬茶", "ingredients": ["石斛5克", "麦冬10克", "五味子3克"],
     "method": "石斛、麦冬、五味子加清水煮20分钟，取汤代茶饮。",
     "efficacy": "益胃生津、滋阴清热，改善胃阴不足、口干烦渴、干咳",
     "suitable_for": ["阴虚", "咽干", "胃痛"], "taboo": ["湿热、痰多者慎用"],
     "seasons": ["秋季"], "regions": ["华南"], "nature": "凉"},
    {"name": "五味子茶", "ingredients": ["五味子5克", "枸杞10克", "蜂蜜适量"],
     "method": "五味子、枸杞放入杯中，沸水冲泡焖15分钟，稍温加蜂蜜饮。",
     "efficacy": "收敛固涩、益气生津，改善久咳虚喘、口干、盗汗、失眠",
     "suitable_for": ["咽干", "咳嗽", "失眠"], "taboo": ["外感发热者慎用"],
     "seasons": ["秋季"], "regions": ["东北"], "nature": "温"},

    # ===== 明目益智类 =====
    {"name": "枸杞菊花茶", "ingredients": ["枸杞10克", "菊花5克", "决明子5克"],
     "method": "三味放入杯中，沸水冲泡焖10分钟，代茶频饮。",
     "efficacy": "清肝明目、补肾益精，改善视物模糊、目赤干涩、用眼疲劳",
     "suitable_for": ["视物模糊", "肝郁", "阴虚"], "taboo": ["脾胃虚寒者少饮"],
     "seasons": ["春季", "秋季"], "regions": [], "nature": "平"},
    {"name": "桑葚茶", "ingredients": ["桑葚干15克", "蜂蜜适量"],
     "method": "桑葚干加清水煮15分钟，取汤稍温加蜂蜜饮。",
     "efficacy": "滋补肝肾、养血明目，改善目暗昏花、头晕耳鸣、健忘",
     "suitable_for": ["视物模糊", "血虚", "腰膝酸软"], "taboo": ["脾虚便溏者少饮"],
     "seasons": ["春季"], "regions": [], "nature": "平"},
    {"name": "菟丝子菊花茶", "ingredients": ["菟丝子10克", "菊花5克", "枸杞10克"],
     "method": "菟丝子炒后捣碎，与菊花、枸杞沸水冲泡焖15分钟，代茶饮。",
     "efficacy": "益肾养肝明目，改善肝肾不足、目暗不明、腰膝酸软",
     "suitable_for": ["视物模糊", "腰膝酸软", "阳虚"], "taboo": ["阴虚火旺者慎用"],
     "seasons": ["秋季"], "regions": [], "nature": "平"},

    # ===== 降脂降压类 =====
    {"name": "绞股蓝茶", "ingredients": ["绞股蓝5克"],
     "method": "绞股蓝放入杯中，沸水冲泡焖10分钟，代茶频饮。",
     "efficacy": "益气健脾、化痰降脂，改善高血脂、疲劳乏力",
     "suitable_for": ["痰湿", "高血脂"], "taboo": ["低血压者慎用"],
     "seasons": ["夏季", "秋季"], "regions": [], "nature": "凉"},
    {"name": "罗布麻茶", "ingredients": ["罗布麻叶5克", "山楂5克"],
     "method": "罗布麻叶、山楂放入杯中，沸水冲泡焖10分钟，代茶饮。",
     "efficacy": "平肝安神、清热降压，改善血压偏高、头痛眩晕、失眠",
     "suitable_for": ["头痛", "失眠", "肝郁"], "taboo": ["低血压者慎用"],
     "seasons": ["夏季"], "regions": [], "nature": "凉"},
    {"name": "苦荞茶", "ingredients": ["苦荞麦15克"],
     "method": "苦荞麦炒香，沸水冲泡焖10分钟，代茶饮，米粒可嚼食。",
     "efficacy": "健脾消食、降脂降糖，改善肥胖、高血脂、糖尿病口渴",
     "suitable_for": ["痰湿", "便秘"], "taboo": ["无"],
     "seasons": ["夏季", "秋季"], "regions": ["西北"], "nature": "平"},
    {"name": "芹菜籽茶", "ingredients": ["芹菜籽5克", "决明子5克"],
     "method": "芹菜籽、决明子加清水煮10分钟，取汁代茶饮。",
     "efficacy": "平肝清热、降压降脂，改善血压偏高、头晕目眩",
     "suitable_for": ["头痛", "肝郁"], "taboo": ["低血压者慎用"],
     "seasons": ["夏季"], "regions": [], "nature": "凉"},

    # ===== 养颜美容类 =====
    {"name": "桃花茶", "ingredients": ["干桃花3克", "蜂蜜适量"],
     "method": "干桃花放入杯中，沸水冲泡焖5分钟，稍温加蜂蜜饮。",
     "efficacy": "活血化瘀、润泽肌肤，改善面色晦暗、黄褐斑、便秘",
     "suitable_for": ["血瘀", "便秘"], "taboo": ["孕妇忌用"],
     "seasons": ["春季"], "regions": [], "nature": "平"},
    {"name": "洛神花茶", "ingredients": ["洛神花5克", "冰糖适量"],
     "method": "洛神花放入杯中，沸水冲泡焖8分钟，加冰糖，冷饮更佳。",
     "efficacy": "生津止渴、消脂降压，改善口干、血脂偏高、皮肤暗沉",
     "suitable_for": ["咽干", "痰湿"], "taboo": ["胃酸过多者少饮"],
     "seasons": ["夏季"], "regions": [], "nature": "凉"},
    {"name": "桂圆红枣枸杞茶", "ingredients": ["桂圆肉10克", "红枣5枚", "枸杞10克"],
     "method": "三味洗净，沸水冲泡焖15分钟，代茶饮，可续水。",
     "efficacy": "补血养颜、安神明目，改善气血不足、面色萎黄、失眠",
     "suitable_for": ["血虚", "失眠", "视物模糊"], "taboo": ["湿热者少饮"],
     "seasons": ["秋季", "冬季"], "regions": [], "nature": "温"},

    # ===== 地区特色养生茶 =====
    {"name": "广东五花茶", "ingredients": ["金银花5克", "菊花5克", "木棉花5克", "槐花5克", "葛花5克"],
     "method": "五朵花洗净，加清水600毫升煮15分钟，取汁代茶饮，可加冰糖。",
     "efficacy": "清热解毒、祛湿消暑，改善夏季湿热、咽喉肿痛、疮疡",
     "suitable_for": ["湿热", "咽干", "湿气重"], "taboo": ["脾胃虚寒者慎用"],
     "seasons": ["夏季"], "regions": ["华南", "港澳台"], "nature": "凉"},
    {"name": "广州祛湿茶", "ingredients": ["土茯苓15克", "薏米20克", "赤小豆20克", "陈皮5克"],
     "method": "四味加清水800毫升煮40分钟，取汤代茶饮。",
     "efficacy": "健脾祛湿、利水消肿，改善湿气重、身重困倦、湿疹",
     "suitable_for": ["湿气重", "湿热", "水肿"], "taboo": ["孕妇慎用"],
     "seasons": ["夏季", "秋季"], "regions": ["华南"], "nature": "平"},
    {"name": "老北京酸梅汤", "ingredients": ["乌梅8枚", "山楂30克", "甘草5克", "陈皮5克", "冰糖适量"],
     "method": "乌梅、山楂、甘草、陈皮加清水1500毫升，大火煮沸转小火煮40分钟，滤渣加冰糖冰镇。",
     "efficacy": "生津止渴、消食开胃，改善暑热口渴、食欲不振",
     "suitable_for": ["咽干", "胃痛", "便秘"], "taboo": ["胃酸过多者少饮"],
     "seasons": ["夏季"], "regions": ["华北"], "nature": "平"},
    {"name": "老北京茉莉花茶", "ingredients": ["茉莉花茶5克"],
     "method": "茉莉花茶放入盖碗，沸水高冲焖3分钟，闻香细啜。",
     "efficacy": "理气开郁、醒脾提神，改善春困乏力、胸闷不舒",
     "suitable_for": ["肝郁", "气滞"], "taboo": ["失眠者午后少饮"],
     "seasons": ["春季"], "regions": ["华北"], "nature": "温"},
    {"name": "东北人参茶", "ingredients": ["人参片3克", "红枣3枚"],
     "method": "人参片、红枣放入杯中，沸水冲泡焖20分钟，小口慢饮，可续水至味淡。",
     "efficacy": "大补元气、复脉固脱，改善气虚乏力、易疲劳、气短",
     "suitable_for": ["气虚", "心悸"], "taboo": ["实热、湿热、孕妇忌用"],
     "seasons": ["冬季"], "regions": ["东北"], "nature": "温"},
    {"name": "东北五味子茶", "ingredients": ["五味子10克", "蜂蜜适量"],
     "method": "五味子捣碎加清水煮15分钟，滤汁稍温加蜂蜜饮。",
     "efficacy": "收敛固涩、益气生津，改善久咳虚喘、口干、健忘",
     "suitable_for": ["咽干", "咳嗽", "失眠"], "taboo": ["外感发热者慎用"],
     "seasons": ["秋季"], "regions": ["东北"], "nature": "温"},
    {"name": "刺五加茶", "ingredients": ["刺五加10克", "枸杞5克"],
     "method": "刺五加、枸杞加清水煮20分钟，取汁代茶饮。",
     "efficacy": "益气健脾、补肾安神，改善疲劳乏力、失眠健忘、腰膝酸软",
     "suitable_for": ["气虚", "失眠", "腰膝酸软"], "taboo": ["阴虚火旺者慎用"],
     "seasons": ["秋季"], "regions": ["东北"], "nature": "温"},
    {"name": "徽州黄山贡菊茶", "ingredients": ["黄山贡菊5克", "枸杞10克"],
     "method": "贡菊、枸杞放入杯中，沸水冲泡焖8分钟，代茶饮。",
     "efficacy": "清肝明目、清热解毒，改善目赤干涩、视物模糊、头晕",
     "suitable_for": ["视物模糊", "肝郁", "咽干"], "taboo": ["脾胃虚寒者少饮"],
     "seasons": ["春季", "秋季"], "regions": ["华东"], "nature": "凉"},
    {"name": "山药薏米茶", "ingredients": ["山药15克", "薏米20克", "茯苓10克"],
     "method": "三味洗净，加清水700毫升煮30分钟，取汤代茶饮。",
     "efficacy": "健脾祛湿、益胃止泻，改善脾虚湿盛、食欲不振、便溏",
     "suitable_for": ["脾虚", "湿气重", "腹泻"], "taboo": ["腹胀者少饮"],
     "seasons": ["秋季"], "regions": ["华东"], "nature": "平"},
    {"name": "湖北茯苓茶", "ingredients": ["茯苓15克", "陈皮5克", "薏米15克"],
     "method": "三味加清水700毫升煮30分钟，取汤代茶饮。",
     "efficacy": "健脾利湿、宁心安神，改善脾虚湿盛、水肿、心神不宁",
     "suitable_for": ["脾虚", "水肿", "失眠"], "taboo": ["阴虚而无湿热者慎用"],
     "seasons": ["夏季"], "regions": ["华中"], "nature": "平"},
    {"name": "湖南金银花凉茶", "ingredients": ["金银花10克", "夏枯草10克", "甘草5克"],
     "method": "三味加清水600毫升煮15分钟，取汁代茶饮，可冰镇。",
     "efficacy": "清热解毒、散结消肿，改善咽喉肿痛、疮疡、暑热",
     "suitable_for": ["咽干", "湿热", "易感冒"], "taboo": ["脾胃虚寒者慎用"],
     "seasons": ["夏季"], "regions": ["华中"], "nature": "寒"},
    {"name": "河南山楂茶", "ingredients": ["山楂15克", "陈皮5克", "蜂蜜适量"],
     "method": "山楂、陈皮加清水煮15分钟，滤汁稍温加蜂蜜饮。",
     "efficacy": "消食化积、活血降脂，改善食积腹胀、高血脂、肥胖",
     "suitable_for": ["胃痛", "痰湿", "高血脂"], "taboo": ["胃酸过多、孕妇慎用"],
     "seasons": ["秋季"], "regions": ["华中"], "nature": "平"},
    {"name": "云南陈皮普洱茶", "ingredients": ["普洱熟茶5克", "陈皮3克"],
     "method": "普洱熟茶、陈皮放入壶中，沸水洗茶一次，再注水焖泡10分钟，出汤代茶饮。",
     "efficacy": "消食去腻、理气化痰、暖胃，改善油腻积滞、痰湿、胃胀",
     "suitable_for": ["痰湿", "胃痛", "高血脂"], "taboo": ["失眠者睡前少饮"],
     "seasons": ["秋季", "冬季"], "regions": ["西南"], "nature": "温"},
    {"name": "四川苦丁茶", "ingredients": ["苦丁茶3克"],
     "method": "苦丁茶放入杯中，沸水冲泡焖5分钟，味苦回甘，可续水。",
     "efficacy": "清热泻火、明目生津，改善口舌生疮、目赤、血压偏高",
     "suitable_for": ["咽干", "头痛"], "taboo": ["脾胃虚寒、经期孕妇慎用"],
     "seasons": ["夏季"], "regions": ["西南"], "nature": "寒"},
    {"name": "贵州刺梨茶", "ingredients": ["刺梨干10克", "冰糖适量"],
     "method": "刺梨干放入杯中，沸水冲泡焖10分钟，加冰糖代茶饮。",
     "efficacy": "健胃消食、补充维C，改善食欲不振、疲劳、免疫力低下",
     "suitable_for": ["脾虚", "易感冒"], "taboo": ["胃酸过多者少饮"],
     "seasons": ["秋季"], "regions": ["西南"], "nature": "平"},
    {"name": "新疆红枣茶", "ingredients": ["新疆红枣8枚", "桂圆肉10克"],
     "method": "红枣去核与桂圆肉加清水煮20分钟，取汤代茶饮，枣肉可食。",
     "efficacy": "补气养血、安神，改善气血不足、面色萎黄、失眠",
     "suitable_for": ["血虚", "气虚", "失眠"], "taboo": ["湿热重者少饮"],
     "seasons": ["冬季"], "regions": ["西北"], "nature": "温"},
    {"name": "宁夏枸杞茶", "ingredients": ["宁夏枸杞15克", "菊花5克"],
     "method": "枸杞、菊花放入杯中，沸水冲泡焖10分钟，代茶饮。",
     "efficacy": "滋补肝肾、清肝明目，改善视物模糊、腰膝酸软、眼干",
     "suitable_for": ["视物模糊", "腰膝酸软", "阴虚"], "taboo": ["脾虚便溏者少饮"],
     "seasons": ["春季", "秋季"], "regions": ["西北"], "nature": "平"},
    {"name": "甘肃百合茶", "ingredients": ["兰州百合20克", "冰糖适量"],
     "method": "鲜百合掰瓣洗净，加清水煮20分钟，加冰糖溶化代茶饮。",
     "efficacy": "养阴润肺、清心安神，改善干咳少痰、口干、失眠",
     "suitable_for": ["阴虚", "咳嗽", "失眠"], "taboo": ["风寒咳嗽、脾胃虚寒者慎用"],
     "seasons": ["秋季"], "regions": ["西北"], "nature": "凉"},
    {"name": "青海黑枸杞茶", "ingredients": ["黑枸杞5克"],
     "method": "黑枸杞放入杯中，60-70度温水冲泡焖5分钟，花青素析出呈蓝色后饮用。",
     "efficacy": "滋补肝肾、益精明目，改善视物模糊、腰膝酸软、抗氧化",
     "suitable_for": ["视物模糊", "腰膝酸软", "阴虚"], "taboo": ["脾虚便溏者少饮"],
     "seasons": ["春季", "秋季"], "regions": ["西北"], "nature": "平"},
    {"name": "香港廿四味凉茶", "ingredients": ["金银花5克", "菊花5克", "桑叶5克", "淡竹叶5克", "夏枯草5克", "甘草3克"],
     "method": "诸味加清水800毫升煮25分钟，滤渣取汁，可加冰糖，冷热皆宜。",
     "efficacy": "清热祛湿、解毒降火，改善熬夜上火、咽喉肿痛、湿热困倦",
     "suitable_for": ["湿热", "咽干", "失眠"], "taboo": ["脾胃虚寒者慎用"],
     "seasons": ["夏季"], "regions": ["港澳台"], "nature": "寒"},
    {"name": "台湾青草茶", "ingredients": ["仙草10克", "薄荷5克", "桑叶5克", "鱼腥草5克"],
     "method": "仙草、桑叶、鱼腥草加清水700毫升煮20分钟，关火前加薄荷焖5分钟，滤汁代茶饮。",
     "efficacy": "清热凉血、解毒利咽，改善暑热烦渴、咽喉肿痛、湿热",
     "suitable_for": ["湿热", "咽干"], "taboo": ["脾胃虚寒者慎用"],
     "seasons": ["夏季"], "regions": ["港澳台"], "nature": "凉"},
    {"name": "港式薏米水", "ingredients": ["薏米30克", "柠檬2片", "蜂蜜适量"],
     "method": "薏米泡2小时煮40分钟至开花，取汤放凉，加柠檬片与蜂蜜调饮。",
     "efficacy": "健脾祛湿、美白肌肤，改善湿气重、水肿、皮肤暗沉",
     "suitable_for": ["湿气重", "水肿", "痰湿"], "taboo": ["孕妇、经期慎用"],
     "seasons": ["夏季", "秋季"], "regions": ["港澳台"], "nature": "平"},
    {"name": "海南椰子茶", "ingredients": ["椰子水300毫升", "薏米20克"],
     "method": "薏米泡发煮30分钟，滤出薏米汤与椰子水混合，冷饮或温饮皆可。",
     "efficacy": "清热生津、健脾祛湿，改善暑热口渴、水肿、皮肤干燥",
     "suitable_for": ["湿热", "咽干", "水肿"], "taboo": ["脾胃虚寒者少饮"],
     "seasons": ["夏季"], "regions": ["华南"], "nature": "凉"},
    {"name": "重庆老鹰茶", "ingredients": ["老鹰茶5克"],
     "method": "老鹰茶放入杯中，沸水冲泡焖5分钟，色如琥珀，回味甘凉。",
     "efficacy": "清热解暑、生津止渴，改善暑热口渴、食欲不振",
     "suitable_for": ["咽干", "湿热"], "taboo": ["失眠者睡前少饮"],
     "seasons": ["夏季"], "regions": ["西南"], "nature": "凉"},
    {"name": "福建铁观音茶", "ingredients": ["铁观音5克"],
     "method": "铁观音投入盖碗，沸水高冲，快出汤，可连续冲泡多次。",
     "efficacy": "提神醒脑、消食去腻，改善饭后油腻、春困、精神不振",
     "suitable_for": ["胃痛", "痰湿"], "taboo": ["失眠者午后少饮"],
     "seasons": ["春季", "秋季"], "regions": ["华东", "港澳台"], "nature": "平"},
    {"name": "台湾乌龙决明子茶", "ingredients": ["乌龙茶5克", "决明子10克"],
     "method": "决明子炒香，与乌龙茶同放壶中，沸水冲泡焖10分钟，出汤代茶饮。",
     "efficacy": "消脂降浊、清肝明目，改善高血脂、肥胖、视物模糊",
     "suitable_for": ["痰湿", "视物模糊", "便秘"], "taboo": ["脾胃虚寒者少饮"],
     "seasons": ["秋季"], "regions": ["港澳台"], "nature": "平"},
]


# 症状规范化映射：茶方中的表述 → 标准症状词（供推荐引擎匹配）
SYMPTOM_EXPAND = {
    "气血不足": ["气虚", "血虚"],
    "神疲乏力": ["气虚"],
    "疲劳乏力": ["气虚"],
    "易疲劳": ["气虚"],
    "气短": ["气虚"],
    "脾虚湿盛": ["脾虚", "湿气重"],
    "肝火旺盛": ["肝郁"],
    "肝火上炎": ["肝郁"],
    "烦躁易怒": ["肝郁"],
    "失眠多梦": ["失眠"],
    "虚烦失眠": ["失眠"],
    "健忘": ["失眠"],
    "心悸心慌": ["心悸"],
    "心慌": ["心悸"],
    "干咳": ["咳嗽"],
    "口干舌燥": ["咽干"],
    "口渴": ["咽干"],
    "咽干": ["咽干"],
    "大便溏稀": ["腹泻"],
    "便溏": ["腹泻"],
    "脘腹胀满": ["胃痛"],
    "胃胀": ["胃痛"],
    "头晕目眩": ["头痛"],
    "手脚冰凉": ["畏寒"],
    "怕冷": ["畏寒"],
    "免疫力低下": ["易感冒"],
    "视物昏花": ["视物模糊"],
    "目赤": ["视物模糊"],
    "目暗": ["视物模糊"],
    "眼干": ["视物模糊"],
    "肾虚": ["腰膝酸软"],
    "咽喉肿痛": ["咽干"],
    "高血压": ["头痛"],
    "血压偏高": ["头痛"],
}


def _expand_symptoms(suitable_for: list) -> list:
    """把茶方症状标签扩成标准症状词并去重。"""
    result = list(suitable_for)
    for s in suitable_for:
        for key, vals in SYMPTOM_EXPAND.items():
            if key in s:
                for v in vals:
                    if v not in result:
                        result.append(v)
    return result


def _build_tea(tea: dict, region: str, season: str, idx: int) -> dict:
    """把茶方实例化为某地区某时令的具体条目。"""
    rid = f"ht_{REGION_ABBR[region]}_{SEASON_ABBR[season]}_{idx:03d}"
    return {
        "id": rid,
        "name": tea["name"],
        "region": region,
        "season": season,
        "dish_type": "茶饮",
        "type": "茶饮",
        "ingredients": tea["ingredients"],
        "method": tea["method"],
        "efficacy": tea["efficacy"],
        "suitable_for": _expand_symptoms(tea["suitable_for"]) + [f"{season}养生"],
        "taboo": tea["taboo"],
        "source": "药食同源养生茶",
        "nature": tea.get("nature", "平"),
    }


def _symptom_tags(tea: dict) -> set:
    return set(tea["suitable_for"])


def _tea_symptoms(t: dict) -> set:
    return set(_expand_symptoms(t["suitable_for"]))


def _teas_for_combo(region: str, season: str, rng: random.Random) -> list:
    """为某个（地区×时令）组合挑选茶方：先地域匹配，再时令匹配，再补充。"""
    candidates = []
    # 1) 地区特色 + 时令匹配（最正宗）
    for t in TEA_BANK:
        if region in t.get("regions", []) and season in t["seasons"]:
            candidates.append(t)
    # 2) 时令匹配（全国通用时令茶）
    for t in TEA_BANK:
        if t not in candidates and season in t["seasons"]:
            candidates.append(t)
    # 3) 其他（兜底补充，保证数量与覆盖）
    for t in TEA_BANK:
        if t not in candidates:
            candidates.append(t)
    return candidates


def _coverage_repair(picked: list, region: str, season: str) -> None:
    """补齐缺失症状：从全库挑选对症茶方加入，保证 24 个核心症状每组合全覆盖。"""
    covered = set()
    for t in picked:
        covered |= _tea_symptoms(t)
    missing = [s for s in ALL_SYMPTOMS if s not in covered]
    if not missing:
        return
    used_names = {t["name"] for t in picked}
    for sym in missing:
        # 优先取时令匹配的对症茶，再取任意对症茶
        best = None
        for t in TEA_BANK:
            if t["name"] in used_names or sym not in _tea_symptoms(t):
                continue
            if season in t.get("seasons", []):
                best = t
                break
        if best is None:
            for t in TEA_BANK:
                if t["name"] not in used_names and sym in _tea_symptoms(t):
                    best = t
                    break
        if best is not None:
            picked.append(best)
            used_names.add(best["name"])
            covered |= _tea_symptoms(best)


# 体质 → 关联养生茶标签（用于体质密度补齐）
CONSTITUTION_TEA_TAGS = {
    "气虚质": ["气虚", "脾虚"],
    "阳虚质": ["阳虚", "畏寒"],
    "阴虚质": ["阴虚", "咽干"],
    "痰湿质": ["痰湿", "湿气重"],
    "湿热质": ["湿热", "湿气重"],
    "血瘀质": ["血瘀"],
    "气郁质": ["气滞", "肝郁"],
    "特禀质": ["易感冒"],
}

# 每个组合每种体质至少对症茶数（支撑"体质精准推荐+一周不重样"）
CONSTITUTION_MIN = 5


def _constitution_density_repair(picked: list, season: str) -> None:
    """体质密度补齐：确保每个（地区×时令）组合内各体质对症茶不少于 CONSTITUTION_MIN 道。"""
    used_names = {t["name"] for t in picked}
    for tags in CONSTITUTION_TEA_TAGS.values():
        matched = [t for t in picked if any(tag in _tea_symptoms(t) for tag in tags)]
        while len(matched) < CONSTITUTION_MIN:
            best = None
            for t in TEA_BANK:
                if t["name"] in used_names:
                    continue
                if not any(tag in _tea_symptoms(t) for tag in tags):
                    continue
                if season in t.get("seasons", []):
                    best = t
                    break
            if best is None:
                for t in TEA_BANK:
                    if t["name"] not in used_names and any(tag in _tea_symptoms(t) for tag in tags):
                        best = t
                        break
            if best is None:
                break
            picked.append(best)
            used_names.add(best["name"])
            matched = [t for t in picked if any(tag in _tea_symptoms(t) for tag in tags)]


def generate() -> list:
    rng = random.Random(20260827)
    recipes = []
    for region in REGIONS:
        for season in SEASONS:
            cands = _teas_for_combo(region, season, rng)
            # 轮换起点，保证不同组合取到的茶方有差异
            start = rng.randrange(0, max(1, len(cands)))
            ordered = cands[start:] + cands[:start]
            picked, used_names = [], set()
            for t in ordered:
                if t["name"] in used_names:
                    continue
                picked.append(t)
                used_names.add(t["name"])
                if len(picked) >= 20:
                    break
            # 症状覆盖补齐（保证 24 症状每组合全部可用）
            _coverage_repair(picked, region, season)
            # 体质密度补齐（保证各体质对症茶足够，支撑精准推荐与周内不重样）
            _constitution_density_repair(picked, season)
            # 按名称排序，id 稳定
            picked_sorted = sorted(picked, key=lambda t: t["name"])
            for i, t in enumerate(picked_sorted):
                recipes.append(_build_tea(t, region, season, i + 1))
    return recipes


if __name__ == "__main__":
    teas = generate()
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(teas, f, ensure_ascii=False, indent=1)
    from collections import Counter
    print(f"养生茶饮总数: {len(teas)}")
    rc = Counter((r["region"], r["season"]) for r in teas)
    for k in sorted(rc):
        print(f"  {k[0]}-{k[1]}: {rc[k]} 道")
    # 每组合症状覆盖检查
    missing = []
    for region in REGIONS:
        for season in SEASONS:
            cov = set()
            for r in teas:
                if r["region"] == region and r["season"] == season:
                    cov.update(r["suitable_for"])
            miss = [s for s in ALL_SYMPTOMS if not any(s in c for c in cov)]
            if miss:
                missing.append((region, season, miss))
    print("症状覆盖缺失:", missing if missing else "无")
