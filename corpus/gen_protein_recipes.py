#!/usr/bin/env python3
"""老年优质蛋白食谱扩充生成器

背景：老年人饮食除清淡外需重点补充优质蛋白质（鱼/虾/贝/禽/瘦肉/蛋/奶/豆制品）。
v2.5 的地区×时令食谱库 1600 道中仅约 25% 含优质蛋白，且部分组合缺"菜式/主食"型，
无法支撑老年用户的每日蛋白质推荐。

本脚本为每个（地区×时令）组合追加"老年优质蛋白食养"食谱，使该组合优质蛋白
食谱数量达到 >= 30 道（占总数的 50% 左右），并重点补充 炖汤/菜式/粥品/主食 类型
（清淡、易消化、高蛋白）。

设计：
1. 真实地方蛋白菜锚点 REGION_PROTEIN_DISHES（每地区若干道，自然、可信）
2. 地区蛋白食材池 + 时令药食同源/时蔬搭档，模板化填充补齐缺口
3. 确定性 seed，可复现、可审计；幂等（重跑不重复追加）

用法：python3 -m corpus.gen_protein_recipes
输出：就地更新 corpus/regional_recipes.json
"""

import json
import os
import random
import zlib
from collections import defaultdict
from typing import Dict, List

OUTPUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "regional_recipes.json")

PROTEIN_MARKER = "老年优质蛋白食养"


def has_protein_ingredient(r) -> bool:
    """权威蛋白检测：优先取 protein 字段，否则匹配食材+菜名关键词"""
    from src.protein import has_quality_protein
    return has_quality_protein(r)

# ==================== 真实地方蛋白菜锚点（每道：真实食材+做法+对症） ====================
REGION_PROTEIN_DISHES = {
    "华北": [
        {"name": "清蒸鲈鱼", "season": "春季", "ingredients": ["鲈鱼1条", "葱丝", "姜丝", "蒸鱼豉油"], "method": "鲈鱼处理干净，加姜丝上锅大火蒸8分钟，取出撒葱丝，淋热油与蒸鱼豉油。", "efficacy": "高蛋白易消化，健脾益气，适合中老年人", "symptom": "疲劳乏力"},
        {"name": "番茄炒蛋", "season": "夏季", "ingredients": ["番茄2个", "鸡蛋3个", "葱花", "盐"], "method": "鸡蛋打散炒熟盛出，番茄切块炒软，回锅鸡蛋加盐调味。", "efficacy": "优质蛋白加番茄红素，健脾开胃", "symptom": "食欲不振"},
        {"name": "白萝卜炖牛腩", "season": "秋季", "ingredients": ["牛腩400克", "白萝卜200克", "葱姜", "八角"], "method": "牛腩焯水，与葱姜八角炖1.5小时，下萝卜再炖20分钟加盐。", "efficacy": "高蛋白温补，益气强筋，秋季进补", "symptom": "腰膝酸软"},
        {"name": "韭菜鸡蛋饼", "season": "春季", "ingredients": ["韭菜150克", "鸡蛋3个", "面粉80克", "盐"], "method": "韭菜切末与蛋液、面粉调糊，平锅少油煎至两面金黄。", "efficacy": "优质蛋白加膳食纤维，温中开胃", "symptom": "阳虚怕冷"},
        {"name": "山药炖鸡汤", "season": "冬季", "ingredients": ["土鸡半只", "山药200克", "红枣4颗", "姜片"], "method": "鸡块焯水，与山药、红枣、姜片同炖1小时，加盐。", "efficacy": "优质蛋白补虚，健脾益胃，冬季温补", "symptom": "气血不足"},
        {"name": "鲫鱼豆腐汤", "season": "夏季", "ingredients": ["鲫鱼1条", "豆腐200克", "姜片", "葱花"], "method": "鲫鱼煎至两面微黄，加开水煮至奶白，下豆腐再煮10分钟，加盐葱花。", "efficacy": "高蛋白低脂，健脾利水，乳白汤易吸收", "symptom": "水肿"},
    ],
    "东北": [
        {"name": "小鸡炖蘑菇", "season": "秋季", "ingredients": ["土鸡半只", "榛蘑100克", "粉条", "葱姜"], "method": "鸡块焯水，榛蘑泡发，同炖40分钟，下粉条再炖10分钟。", "efficacy": "优质蛋白，温中益气，秋季滋补", "symptom": "疲劳乏力"},
        {"name": "清蒸鲶鱼", "season": "夏季", "ingredients": ["鲶鱼1条", "姜丝", "葱段", "蒸鱼豉油"], "method": "鲶鱼处理干净，加姜丝蒸10分钟，淋热油与蒸鱼豉油。", "efficacy": "高蛋白易消化，补中益阳", "symptom": "阳虚怕冷"},
        {"name": "东北大拉皮配鸡丝", "season": "夏季", "ingredients": ["鸡胸肉150克", "拉皮200克", "黄瓜丝", "麻酱"], "method": "鸡胸肉煮熟撕丝，与拉皮、黄瓜丝拌匀，淋麻酱汁。", "efficacy": "优质蛋白低脂，清爽开胃", "symptom": "食欲不振"},
        {"name": "菠菜猪肝汤", "season": "春季", "ingredients": ["猪肝150克", "菠菜100克", "姜丝", "枸杞"], "method": "猪肝切片焯水，与姜丝煮2分钟，下菠菜枸杞再煮1分钟。", "efficacy": "优质蛋白补铁，养肝明目", "symptom": "贫血"},
        {"name": "羊肉萝卜汤", "season": "冬季", "ingredients": ["羊肉300克", "白萝卜200克", "姜片", "枸杞"], "method": "羊肉焯水，与姜片炖1小时，下萝卜再煮20分钟，加枸杞。", "efficacy": "优质蛋白温补，驱寒暖身", "symptom": "手脚冰凉"},
        {"name": "韭菜炒蛋", "season": "春季", "ingredients": ["韭菜200克", "鸡蛋3个", "盐"], "method": "韭菜切段，蛋液炒熟盛出，再炒韭菜，合炒调味。", "efficacy": "优质蛋白，温中行气助阳", "symptom": "阳虚怕冷"},
    ],
    "华东": [
        {"name": "清蒸鳜鱼", "season": "春季", "ingredients": ["鳜鱼1条", "葱姜", "蒸鱼豉油", "料酒"], "method": "鳜鱼处理干净，加料酒姜丝蒸8分钟，淋热油豉油。", "efficacy": "高蛋白低脂，健脾益胃，江南时令名菜", "symptom": "疲劳乏力"},
        {"name": "老鸭冬瓜汤", "season": "夏季", "ingredients": ["老鸭半只", "冬瓜300克", "薏米30克", "姜片"], "method": "老鸭焯水，薏米浸泡，同煲1.5小时，下冬瓜再煲20分钟。", "efficacy": "优质蛋白清补，祛湿解暑", "symptom": "湿热内蕴"},
        {"name": "虾仁蒸蛋", "season": "春季", "ingredients": ["鲜虾仁100克", "鸡蛋3个", "温水", "葱花"], "method": "蛋液加温水过筛，铺虾仁，盖保鲜膜蒸10分钟，撒葱花淋香油。", "efficacy": "优质蛋白双来源，滑嫩易消化，老年最佳", "symptom": "疲劳乏力"},
        {"name": "茭白炒鳝丝", "season": "夏季", "ingredients": ["黄鳝丝200克", "茭白150克", "姜蒜", "料酒"], "method": "鳝丝焯水，茭白切丝，热油爆香姜蒜，下鳝丝茭白快炒调味。", "efficacy": "优质蛋白补虚，清热生津", "symptom": "阴虚火旺"},
        {"name": "山药排骨汤", "season": "秋季", "ingredients": ["排骨300克", "山药200克", "红枣4颗", "姜片"], "method": "排骨焯水，山药切段，同炖1小时加盐。", "efficacy": "优质蛋白，健脾益胃，秋季润燥", "symptom": "脾虚湿盛"},
        {"name": "酒酿蛋花汤", "season": "冬季", "ingredients": ["酒酿200克", "鸡蛋2个", "枸杞", "冰糖"], "method": "酒酿加水煮开，淋蛋液成花，加枸杞冰糖。", "efficacy": "优质蛋白温补，养血暖身", "symptom": "气血不足"},
    ],
    "华中": [
        {"name": "武昌鱼", "season": "秋季", "ingredients": ["武昌鱼1条", "葱姜", "蒸鱼豉油"], "method": "武昌鱼处理干净，加姜片蒸10分钟，淋热油豉油。", "efficacy": "高蛋白健脾，湖北名菜，易消化", "symptom": "食欲不振"},
        {"name": "冬瓜排骨汤", "season": "夏季", "ingredients": ["排骨300克", "冬瓜300克", "姜片"], "method": "排骨焯水，同炖1小时，下冬瓜再煮20分钟。", "efficacy": "优质蛋白清热，利水消肿", "symptom": "水肿"},
        {"name": "农家蒸蛋", "season": "春季", "ingredients": ["鸡蛋3个", "温水", "葱花", "香油"], "method": "蛋液加温水过筛，蒸10分钟，淋香油撒葱花。", "efficacy": "优质蛋白，细嫩易消化，适合老人", "symptom": "疲劳乏力"},
        {"name": "莲藕排骨汤", "season": "秋季", "ingredients": ["排骨300克", "莲藕300克", "姜片"], "method": "排骨焯水，莲藕切块，同炖1小时加盐。", "efficacy": "优质蛋白，健脾开胃，秋季润燥", "symptom": "脾虚湿盛"},
        {"name": "红菜苔炒腊肉", "season": "冬季", "ingredients": ["红菜苔300克", "腊肉100克", "蒜片"], "method": "腊肉煸炒出油，下红菜苔、蒜片快炒。", "efficacy": "优质蛋白，开胃活血", "symptom": "食欲不振"},
        {"name": "鲫鱼萝卜丝汤", "season": "冬季", "ingredients": ["鲫鱼1条", "白萝卜150克", "姜片", "葱花"], "method": "鲫鱼煎黄，加开水煮至奶白，下萝卜丝煮10分钟调味。", "efficacy": "高蛋白，健脾化痰", "symptom": "肺燥干咳"},
    ],
    "华南": [
        {"name": "清蒸鲈鱼", "season": "夏季", "ingredients": ["鲈鱼1条", "姜丝", "葱丝", "蒸鱼豉油"], "method": "鲈鱼处理干净，加姜丝蒸8分钟，淋热油豉油。", "efficacy": "高蛋白低脂，清淡易消化", "symptom": "疲劳乏力"},
        {"name": "五指毛桃煲鸡汤", "season": "春季", "ingredients": ["五指毛桃30克", "土鸡半只", "红枣5颗", "姜片"], "method": "鸡块焯水，与五指毛桃、红枣、姜片同煲1小时。", "efficacy": "优质蛋白，健脾补肺", "symptom": "脾虚湿盛"},
        {"name": "虾仁蒸水蛋", "season": "秋季", "ingredients": ["鲜虾仁80克", "鸡蛋3个", "温水", "葱花"], "method": "蛋液加温水过筛，铺虾仁蒸10分钟，淋香油。", "efficacy": "优质蛋白双来源，嫩滑易消化", "symptom": "气血不足"},
        {"name": "冬瓜薏米老鸭汤", "season": "夏季", "ingredients": ["老鸭半只", "冬瓜300克", "薏米40克", "姜片"], "method": "老鸭焯水，薏米浸泡，同煲1.5小时，下冬瓜再煲20分钟。", "efficacy": "优质蛋白清热祛湿", "symptom": "湿热内蕴"},
        {"name": "石斛瘦肉汤", "season": "秋季", "ingredients": ["猪瘦肉300克", "石斛15克", "红枣4颗", "姜片"], "method": "瘦肉焯水，与石斛、红枣同煲1小时，加盐。", "efficacy": "优质蛋白，滋阴生津", "symptom": "阴虚火旺"},
        {"name": "黄芪乌鸡汤", "season": "冬季", "ingredients": ["乌鸡半只", "黄芪15克", "红枣5颗", "枸杞"], "method": "乌鸡焯水，与黄芪、红枣同炖1.5小时，加枸杞。", "efficacy": "优质蛋白，补气养血", "symptom": "气血不足"},
    ],
    "西南": [
        {"name": "天麻炖鱼头", "season": "春季", "ingredients": ["鱼头1个", "天麻15克", "生姜", "葱"], "method": "鱼头煎至微黄，与天麻、姜片同炖40分钟。", "efficacy": "优质蛋白，平肝熄风", "symptom": "头晕目眩"},
        {"name": "酸汤鱼", "season": "夏季", "ingredients": ["鲜鱼1条", "番茄酸汤500毫升", "木姜子", "豆芽"], "method": "酸汤煮开，下鱼块、豆芽煮熟，加木姜子调味。", "efficacy": "优质蛋白开胃，健脾生津", "symptom": "食欲不振"},
        {"name": "山药炖乌鸡", "season": "冬季", "ingredients": ["乌鸡半只", "山药200克", "红枣4颗", "姜片"], "method": "乌鸡焯水，山药切段，同炖1.5小时。", "efficacy": "优质蛋白，健脾补肾", "symptom": "腰膝酸软"},
        {"name": "番茄牛肉汤", "season": "秋季", "ingredients": ["牛肉300克", "番茄2个", "姜片", "洋葱"], "method": "牛肉切块焯水，番茄炒出沙，同炖1.5小时。", "efficacy": "优质蛋白补铁，开胃", "symptom": "贫血"},
        {"name": "苦荞鸡蛋饼", "season": "夏季", "ingredients": ["苦荞粉100克", "鸡蛋3个", "葱花", "盐"], "method": "苦荞粉蛋液葱花调糊，平锅煎至两面金黄。", "efficacy": "优质蛋白加粗粮，降脂饱腹", "symptom": "高血脂"},
        {"name": "腊肉炒豌豆", "season": "春季", "ingredients": ["腊肉100克", "嫩豌豆200克", "姜蒜"], "method": "腊肉煸炒出油，下豌豆、姜蒜炒熟调味。", "efficacy": "优质蛋白，健脾开胃", "symptom": "食欲不振"},
    ],
    "西北": [
        {"name": "清炖羊排", "season": "冬季", "ingredients": ["羊排500克", "白萝卜200克", "姜片", "枸杞"], "method": "羊排冷水下锅焯水，加姜片炖1.5小时，下萝卜再煮20分钟。", "efficacy": "优质蛋白温补，驱寒强筋", "symptom": "手脚冰凉"},
        {"name": "番茄鸡蛋面", "season": "夏季", "ingredients": ["面条200克", "番茄2个", "鸡蛋2个", "葱花"], "method": "番茄炒软加水煮开，卧入蛋花，下面条煮熟调味。", "efficacy": "优质蛋白主食，开胃易消化", "symptom": "食欲不振"},
        {"name": "枸杞炖羊排", "season": "秋季", "ingredients": ["羊排500克", "枸杞15克", "姜片", "料酒"], "method": "羊排焯水，与枸杞、姜片同炖1.5小时。", "efficacy": "优质蛋白，滋补肝肾", "symptom": "腰膝酸软"},
        {"name": "羊肉汤面", "season": "冬季", "ingredients": ["羊肉200克", "面条200克", "香菜", "白萝卜"], "method": "羊肉煮汤，下萝卜片，面条煮熟捞入，浇羊肉汤撒香菜。", "efficacy": "优质蛋白暖胃，益气补虚", "symptom": "阳虚怕冷"},
        {"name": "香椿拌豆腐", "season": "春季", "ingredients": ["香椿150克", "豆腐200克", "香油", "盐"], "method": "香椿焯水切末，豆腐切块，加香油盐拌匀。", "efficacy": "植物蛋白，清热健胃", "symptom": "食欲不振"},
        {"name": "牛奶鸡蛋醪糟", "season": "春季", "ingredients": ["牛奶400毫升", "鸡蛋2个", "醪糟100克", "枸杞"], "method": "牛奶煮开，淋蛋液，加醪糟、枸杞再煮2分钟。", "efficacy": "优质蛋白（奶+蛋），温补养胃", "symptom": "气血不足"},
    ],
    "港澳台": [
        {"name": "清蒸石斑鱼", "season": "夏季", "ingredients": ["石斑鱼1条", "姜丝", "葱丝", "蒸鱼豉油"], "method": "石斑鱼处理干净，加姜丝蒸8分钟，淋热油豉油。", "efficacy": "高蛋白低脂，滋补易消化", "symptom": "疲劳乏力"},
        {"name": "花胶炖鸡汤", "season": "冬季", "ingredients": ["花胶50克", "土鸡半只", "红枣5颗", "姜片"], "method": "花胶泡发切块，鸡块焯水，同炖1.5小时。", "efficacy": "优质蛋白胶质，滋阴养颜", "symptom": "气血不足"},
        {"name": "虾仁云吞", "season": "秋季", "ingredients": ["鲜虾仁150克", "云吞皮", "猪肉馅100克", "葱花"], "method": "虾仁猪肉馅调馅，包云吞，煮至浮起，连汤食用。", "efficacy": "优质蛋白双来源，暖胃", "symptom": "食欲不振"},
        {"name": "椰汁炖鸡", "season": "夏季", "ingredients": ["椰子1个", "土鸡半只", "红枣4颗"], "method": "取椰汁椰肉，与焯水鸡块同炖1小时。", "efficacy": "优质蛋白，益气养阴", "symptom": "阴虚火旺"},
        {"name": "金线莲鸡汤", "season": "春季", "ingredients": ["金线莲30克", "土鸡半只", "红枣4颗"], "method": "鸡块焯水，与金线莲、红枣同炖1小时。", "efficacy": "优质蛋白，清热除湿", "symptom": "湿热内蕴"},
        {"name": "山药排骨汤", "season": "冬季", "ingredients": ["排骨300克", "山药200克", "枸杞", "姜片"], "method": "排骨焯水，山药切段，同炖1小时，加枸杞。", "efficacy": "优质蛋白，健脾益胃", "symptom": "脾虚湿盛"},
    ],
}

# ==================== 地区优质蛋白食材池（自然名称，供模板填充） ====================
# 每项: (食材名, 类别)  类别: fish/shrimp/poultry/meat/egg/tofu/dairy
REGION_PROTEIN_POOL = {
    "华北": [("鲫鱼", "fish"), ("鲈鱼", "fish"), ("带鱼", "fish"), ("草鱼", "fish"),
             ("鲜虾", "shrimp"), ("鸡蛋", "egg"), ("豆腐", "tofu"), ("豆腐干", "tofu"),
             ("鸡胸肉", "poultry"), ("土鸡", "poultry"), ("猪瘦肉", "meat"), ("排骨", "meat"),
             ("牛腩", "meat"), ("羊肉", "meat"), ("牛奶", "dairy")],
    "东北": [("鲤鱼", "fish"), ("鲶鱼", "fish"), ("草鱼", "fish"), ("带鱼", "fish"),
             ("鲜虾", "shrimp"), ("鸡蛋", "egg"), ("豆腐", "tofu"), ("干豆腐", "tofu"),
             ("鸡肉", "poultry"), ("土鸡", "poultry"), ("猪肉", "meat"), ("排骨", "meat"),
             ("牛肉", "meat"), ("羊肉", "meat"), ("牛奶", "dairy")],
    "华东": [("鲫鱼", "fish"), ("鳜鱼", "fish"), ("鲈鱼", "fish"), ("银鱼", "fish"), ("鳝鱼", "fish"),
             ("鲜虾", "shrimp"), ("河虾", "shrimp"), ("鸡蛋", "egg"), ("豆腐", "tofu"), ("香干", "tofu"),
             ("鸡胸肉", "poultry"), ("老鸭", "poultry"), ("土鸡", "poultry"), ("猪瘦肉", "meat"),
             ("排骨", "meat"), ("五花肉", "meat"), ("牛奶", "dairy")],
    "华中": [("鲫鱼", "fish"), ("武昌鱼", "fish"), ("草鱼", "fish"), ("鳊鱼", "fish"), ("鳝鱼", "fish"),
             ("鲜虾", "shrimp"), ("鸡蛋", "egg"), ("豆腐", "tofu"), ("豆皮", "tofu"),
             ("土鸡", "poultry"), ("老鸭", "poultry"), ("猪瘦肉", "meat"), ("排骨", "meat"),
             ("腊肉", "meat"), ("牛肉", "meat"), ("牛奶", "dairy")],
    "华南": [("鲈鱼", "fish"), ("鲫鱼", "fish"), ("草鱼", "fish"), ("石斑鱼", "fish"), ("带鱼", "fish"),
             ("鲜虾", "shrimp"), ("基围虾", "shrimp"), ("花蛤", "shrimp"), ("鸡蛋", "egg"),
             ("豆腐", "tofu"), ("腐竹", "tofu"), ("土鸡", "poultry"), ("老鸭", "poultry"),
             ("乌鸡", "poultry"), ("猪瘦肉", "meat"), ("排骨", "meat"), ("牛奶", "dairy")],
    "西南": [("鲫鱼", "fish"), ("草鱼", "fish"), ("鲈鱼", "fish"), ("鳝鱼", "fish"), ("鱼头", "fish"),
             ("鲜虾", "shrimp"), ("鸡蛋", "egg"), ("豆腐", "tofu"), ("豆花", "tofu"),
             ("土鸡", "poultry"), ("乌鸡", "poultry"), ("老鸭", "poultry"), ("牛肉", "meat"),
             ("羊肉", "meat"), ("排骨", "meat"), ("猪瘦肉", "meat"), ("牛奶", "dairy")],
    "西北": [("鲤鱼", "fish"), ("草鱼", "fish"), ("鲫鱼", "fish"), ("带鱼", "fish"),
             ("鲜虾", "shrimp"), ("鸡蛋", "egg"), ("豆腐", "tofu"), ("豆浆", "dairy"), ("牛奶", "dairy"),
             ("鸡肉", "poultry"), ("羊肉", "meat"), ("羊排", "meat"), ("牛肉", "meat"),
             ("牛腩", "meat"), ("排骨", "meat"), ("猪瘦肉", "meat")],
    "港澳台": [("石斑鱼", "fish"), ("鲫鱼", "fish"), ("鲈鱼", "fish"), ("鲜虾", "shrimp"),
               ("花胶", "fish"), ("鲍鱼", "fish"), ("鸡蛋", "egg"), ("豆腐", "tofu"), ("腐竹", "tofu"),
               ("土鸡", "poultry"), ("老鸭", "poultry"), ("乌鸡", "poultry"), ("猪瘦肉", "meat"),
               ("排骨", "meat"), ("牛奶", "dairy")],
}

# ==================== 时令搭档（药食同源/时蔬）+ 做法 ====================
SEASON_PARTNER = {
    "春季": ["枸杞", "山药", "菠菜", "韭菜", "豌豆", "春笋", "荠菜", "马兰头", "莴笋", "香菇"],
    "夏季": ["冬瓜", "丝瓜", "苦瓜", "番茄", "黄瓜", "藕带", "绿豆芽", "海带", "薏米", "赤小豆"],
    "秋季": ["百合", "银耳", "雪梨", "玉竹", "莲藕", "南瓜", "板栗", "山药", "白萝卜", "玉米"],
    "冬季": ["当归", "黄芪", "红枣", "桂圆", "生姜", "白萝卜", "山药", "板栗", "核桃", "党参"],
}

# 类型→(名称后缀, 方法模板)
# protein 为主料名，partner 为搭档名
DOSE = {
    "鲫鱼": "鲫鱼1条", "鲈鱼": "鲈鱼1条", "草鱼": "草鱼1条", "鲤鱼": "鲤鱼1条", "鳜鱼": "鳜鱼1条",
    "武昌鱼": "武昌鱼1条", "鳊鱼": "鳊鱼1条", "鲶鱼": "鲶鱼1条", "带鱼": "带鱼2段", "银鱼": "银鱼100克",
    "鳝鱼": "黄鳝150克", "石斑鱼": "石斑鱼1条", "鱼头": "胖头鱼头1个", "花胶": "花胶30克", "鲍鱼": "鲍鱼4只",
    "鲜虾": "鲜虾150克", "河虾": "河虾150克", "基围虾": "基围虾150克", "花蛤": "花蛤200克",
    "猪肝": "猪肝150克", "黄鳝": "黄鳝150克", "黄鳝丝": "黄鳝丝200克",
    "鸡蛋": "鸡蛋3个", "豆腐": "豆腐200克", "豆腐干": "豆腐干100克", "香干": "香干100克",
    "干豆腐": "干豆腐150克", "豆皮": "豆皮150克", "腐竹": "腐竹50克", "豆花": "豆花200克",
    "土鸡": "土鸡半只", "鸡肉": "鸡肉200克", "鸡胸肉": "鸡胸肉200克", "老鸭": "老鸭半只",
    "乌鸡": "乌鸡半只", "猪瘦肉": "猪瘦肉200克", "猪肉": "猪肉200克", "排骨": "排骨300克",
    "五花肉": "五花肉200克", "腊肉": "腊肉100克", "牛肉": "牛肉250克", "牛腩": "牛腩300克",
    "羊肉": "羊肉250克", "羊排": "羊排400克", "牛奶": "牛奶400毫升", "豆浆": "豆浆400毫升",
}

PARTNER_DOSE = {
    "枸杞": "枸杞10克", "山药": "山药150克", "菠菜": "菠菜100克", "韭菜": "韭菜100克", "豌豆": "嫩豌豆150克",
    "春笋": "春笋150克", "荠菜": "荠菜100克", "马兰头": "马兰头100克", "莴笋": "莴笋150克", "香菇": "香菇80克",
    "冬瓜": "冬瓜200克", "丝瓜": "丝瓜150克", "苦瓜": "苦瓜150克", "番茄": "番茄2个", "黄瓜": "黄瓜1根",
    "藕带": "藕带150克", "绿豆芽": "绿豆芽150克", "海带": "海带50克", "薏米": "薏米30克", "赤小豆": "赤小豆30克",
    "百合": "百合20克", "银耳": "银耳10克", "雪梨": "雪梨1个", "玉竹": "玉竹8克", "莲藕": "莲藕200克",
    "南瓜": "南瓜150克", "板栗": "板栗100克", "白萝卜": "白萝卜150克", "玉米": "玉米1根",
    "当归": "当归6克", "黄芪": "黄芪15克", "红枣": "红枣4颗", "桂圆": "桂圆肉10克", "生姜": "生姜3片",
    "核桃": "核桃30克", "党参": "党参10克",
}

# 症状循环（保证对症覆盖）
SYMPTOM_CYCLE = [
    "脾虚湿盛", "食欲不振", "疲劳乏力", "气血不足", "阴虚火旺", "阳虚怕冷",
    "肺燥干咳", "失眠多梦", "便秘", "肝火旺盛", "湿热内蕴", "腰膝酸软",
    "水肿", "口干舌燥", "手脚冰凉", "高血脂", "高血压", "糖尿病", "贫血",
]

EFFICACY_BY_SYMPTOM = {
    "脾虚湿盛": "健脾祛湿", "食欲不振": "健脾开胃", "疲劳乏力": "益气健脾",
    "气血不足": "补气养血", "阴虚火旺": "滋阴润燥", "阳虚怕冷": "温阳暖身",
    "肺燥干咳": "润肺生津", "失眠多梦": "养心安神", "便秘": "润肠通便",
    "肝火旺盛": "平肝清热", "湿热内蕴": "清热利湿", "腰膝酸软": "强筋壮骨",
    "水肿": "利水消肿", "口干舌燥": "生津止渴", "手脚冰凉": "温经散寒",
    "高血脂": "高蛋白低脂", "高血压": "高蛋白低盐", "糖尿病": "高蛋白控糖", "贫血": "补铁养血",
}

TABOO_BY_SYMPTOM = {
    "高血脂": ["控制动物内脏摄入", "少油烹调"],
    "高血压": ["少盐烹调", "控制肥肉"],
    "糖尿病": ["不加糖", "控制主食量"],
    "痛风": ["急性发作期避开高嘌呤海鲜"],
    "肺燥干咳": ["风寒咳嗽者不宜"],
    "阳虚怕冷": ["阴虚火旺者少食"],
    "阴虚火旺": ["阳虚怕冷者少食"],
    "湿热内蕴": ["虚寒体质慎用"],
    "腹泻便溏": ["便秘者不宜"],
}


def _protein_of(ingredients: List[str]) -> str:
    """从食材中识别优质蛋白来源名（用于 frontend 展示）"""
    for ing in ingredients:
        for name in DOSE:
            if name in ing:
                return name
    return ""


def _make_id(region: str, season: str, idx: int) -> str:
    region_code = {"华北": "hb", "东北": "db", "华东": "hd", "华中": "hz",
                   "华南": "hn", "西南": "xn", "西北": "xb", "港澳台": "gat"}[region]
    season_code = {"春季": "spr", "夏季": "sum", "秋季": "aut", "冬季": "win"}[season]
    return f"rr_{region_code}_{season_code}_p{idx:03d}"


def _fill_dish(protein: str, category: str, partner: str, season: str,
               symptom: str, rng: random.Random, region: str, dtype: str = None) -> Dict:
    """模板化生成一道高蛋白菜式/汤/粥/主食（确定性命名：每个蛋白质×搭档对唯一一道菜）"""
    pd = DOSE[protein]
    qd = PARTNER_DOSE.get(partner, f"{partner}适量")
    # 蛋白质显示名（虾类用"虾仁"更自然）
    pname = "虾仁" if category == "shrimp" and protein in ("鲜虾", "河虾", "基围虾") else protein
    h = zlib.crc32(f"{protein}|{partner}|{dtype}".encode())
    if dtype is None:
        dtype = rng.choice(["炖汤", "菜式", "菜式", "炖汤", "粥品", "主食"])

    if dtype == "炖汤":
        name = f"{partner}{pname}汤"
        ings = [pd, qd, "姜片2片"]
        method = f"将{protein}处理干净（肉类焯水），与{partner}、姜片一同放入砂锅，加足量清水，大火煮沸转小火炖至软烂，出锅前加盐调味，少油清淡。"
    elif dtype == "粥品":
        name = f"{partner}{pname}粥"
        ings = [pd, qd, "大米或小米80克"]
        method = f"大米淘洗加水煮粥，粥将熟时下{protein}与{partner}，煮至食材熟透，加盐或调味即可，绵软易消化，适合老年人。"
    elif dtype == "菜式":
        if category in ("fish", "shrimp"):
            verbs = ["蒸", "焖", "烧", "烩"]
            verb = verbs[h % len(verbs)]
            name = f"{partner}{verb}{pname}"
            ings = [pd, qd, "姜丝少许"]
            method = f"{protein}处理干净，与{partner}、姜丝同置盘中，{verb}制至熟透（蒸8-10分钟），淋少许蒸鱼豉油或香油，清淡少油。"
        elif category == "poultry":
            verbs = ["炖", "焖", "烧"]
            verb = verbs[h % len(verbs)]
            name = f"{partner}{verb}{pname}"
            ings = [pd, qd, "葱姜适量"]
            method = f"{protein}切块焯水，热锅少油爆香葱姜，下{protein}与{partner}{verb}至熟软，加盐调味，少油少盐。"
        elif category == "egg":
            forms = ["蒸蛋", "鸡蛋羹", "蛋汤"]
            form = forms[h % len(forms)]
            name = f"{partner}{form}"
            ings = [DOSE["鸡蛋"], qd, "盐适量"]
            if form == "蒸蛋":
                method = f"鸡蛋打散，加{partner}与温水拌匀，上锅蒸10分钟，淋少许香油，嫩滑易消化。"
            elif form == "鸡蛋羹":
                method = f"鸡蛋打散加温水过筛，拌入{partner}，盖保鲜膜蒸10分钟，淋香油。"
            else:
                method = f"锅中加水煮开，淋入蛋液成花，加{partner}再煮2分钟，加盐调味。"
        elif category == "tofu":
            verbs = ["炖", "烧", "烩"]
            verb = verbs[h % len(verbs)]
            name = f"{partner}{verb}豆腐"
            ings = [DOSE["豆腐"], qd, "葱花少许"]
            method = f"豆腐切块，{partner}处理干净，锅中少油炒香{partner}，加豆腐与少许清水{verb}煮10分钟，加盐调味，清淡少油。"
        elif category == "dairy":
            # 奶类不宜炒烧，采用"羹"式
            name = f"{partner}{pname}羹"
            ings = [pd, qd, "冰糖或盐少许"]
            method = f"{protein}煮至微沸，加入{partner}调匀，小火煮至浓稠成羹，适量调味，温润易消化。"
        else:  # meat
            verbs = ["炒", "焖", "烧"]
            verb = verbs[h % len(verbs)]
            name = f"{partner}{verb}{pname}"
            ings = [pd, qd, "葱姜适量"]
            method = f"{protein}切片（或切块）腌制，热锅少油爆香葱姜，下{protein}炒至变色，加{partner}{verb}至熟，加盐调味，少油少盐。"
    else:  # 主食
        if category in ("meat", "poultry", "fish"):
            name = f"{partner}{pname}汤面"
            ings = [pd, "面条150克", qd]
            method = f"{protein}处理干净煮汤，下面条煮熟，配{partner}，少盐调味。"
        elif category == "shrimp":
            name = f"{partner}{pname}蛋炒饭"
            ings = [pd, DOSE["鸡蛋"], "米饭200克", qd]
            method = f"热锅少油，先炒蛋与{protein}，下米饭与{partner}翻炒均匀，加盐调味。"
        elif category == "egg":
            name = f"{partner}鸡蛋面"
            ings = [DOSE["鸡蛋"], "面条150克", qd]
            method = f"锅中少油炒{partner}，加水煮开，卧入鸡蛋，下面条煮熟调味。"
        elif category == "dairy":
            name = f"{partner}{pname}糊"
            ings = [pd, qd, "淀粉少许"]
            method = f"{protein}加热，调入{partner}与少量水淀粉，小火搅至浓稠成糊，温润易消化。"
        else:
            name = f"{partner}豆腐面"
            ings = [DOSE["豆腐"], "面条150克", qd]
            method = f"豆腐切块，锅中少油炒香{partner}，加水煮开，下豆腐与面条煮熟，加盐调味。"

    # 实际用到的蛋白（豆/蛋/奶类以盘中实物为准，避免标签与食材不符）
    if category == "tofu":
        used_protein = "豆腐"
    elif category == "egg":
        used_protein = "鸡蛋"
    elif category == "dairy":
        used_protein = pname
    else:
        used_protein = protein

    efficacy = f"优质蛋白（{used_protein}），{EFFICACY_BY_SYMPTOM.get(symptom, '调理养生')}，对{symptom}有辅助调理作用"
    taboo = TABOO_BY_SYMPTOM.get(symptom, ["少油少盐烹调，慢性病患者遵医嘱"])
    return {
        "name": name, "dtype": dtype, "ingredients": ings, "method": method,
        "efficacy": efficacy, "symptom": symptom, "taboo": taboo,
        "protein_label": used_protein,
    }


def generate(target_protein: int = 32, seed: int = 20260828) -> Dict[str, List]:
    """为每个（地区×时令）组合追加优质蛋白食谱，返回 region→season→[recipe]"""
    rng = random.Random(seed)
    existing = json.load(open(OUTPUT_FILE, encoding="utf-8"))

    # 现有蛋白检测
    def has_protein(r):
        return has_protein_ingredient(r)

    # 统计每个组合现有数量与已有蛋白质菜名
    by_combo = defaultdict(list)
    for r in existing:
        by_combo[(r["region"], r["season"])].append(r)
    added_any = False
    seasons = ["春季", "夏季", "秋季", "冬季"]
    total_added = 0

    for region, pool in REGION_PROTEIN_POOL.items():
        for season in seasons:
            combo_recipes = by_combo.get((region, season), [])
            existing_names = {r["name"] for r in combo_recipes}
            current_protein = sum(1 for r in combo_recipes if has_protein(r))
            # 目标：本组合优质蛋白食谱数 >= target_protein
            need = max(0, target_protein - current_protein)
            if need == 0:
                continue
            # 先加入该组合可用的真实蛋白菜锚点（未重复的）
            anchors = [a for a in REGION_PROTEIN_DISHES.get(region, [])
                       if a["season"] == season and a["name"] not in existing_names]
            # 本地化 rng（region+season 固定，CRC32 保证跨进程确定性）
            local_rng = random.Random(seed + zlib.crc32(f"{region}{season}".encode()) % 100000)
            added = 0
            counters = 0
            # 现有蛋白质菜的 id 序号从 p001 开始
            for a in anchors:
                if added >= need:
                    break
                counters += 1
                rid = _make_id(region, season, counters)
                rec = {
                    "id": rid, "name": a["name"], "region": region, "season": season,
                    "dish_type": _infer_dtype(a), "type": _infer_dtype(a),
                    "ingredients": a["ingredients"], "method": a["method"],
                    "efficacy": a["efficacy"],
                    "suitable_for": [a["symptom"], f"{season}养生", "优质蛋白补充"],
                    "taboo": ["少油少盐烹调，慢性病患者遵医嘱"],
                    "source": PROTEIN_MARKER,
                    "protein": _protein_of(a["ingredients"]),
                }
                combo_recipes.append(rec)
                existing_names.add(a["name"])
                added += 1
                total_added += 1
                added_any = True
            # 模板填充剩余缺口：蛋白质×搭档×类型 全组合洗牌，保证可达目标且名称不重复
            partner_pool = SEASON_PARTNER[season]
            type_pool_fill = ["炖汤", "菜式", "菜式", "粥品", "主食"]
            # 构造候选组合（去重后足够支撑 need）
            combos = []
            for protein, category in pool:
                for partner in partner_pool:
                    for dtype in type_pool_fill:
                        combos.append((protein, category, partner, dtype))
            local_rng.shuffle(combos)
            added_fill = 0
            # counters 从锚点数开始递增（已由锚点循环累积）
            for combo_idx, (protein, category, partner, dtype) in enumerate(combos):
                if added + added_fill >= need:
                    break
                if combo_idx >= 2000:
                    break
                symptom = SYMPTOM_CYCLE[(combo_idx + len(region) + len(season)) % len(SYMPTOM_CYCLE)]
                dish = _fill_dish(protein, category, partner, season, symptom, local_rng, region, dtype)
                if dish["name"] in existing_names:
                    continue
                counters += 1
                rid = _make_id(region, season, counters)
                rec = {
                    "id": rid, "name": dish["name"], "region": region, "season": season,
                    "dish_type": dish["dtype"], "type": dish["dtype"],
                    "ingredients": dish["ingredients"], "method": dish["method"],
                    "efficacy": dish["efficacy"],
                    "suitable_for": [dish["symptom"], f"{season}养生", "优质蛋白补充"],
                    "taboo": dish["taboo"],
                    "source": PROTEIN_MARKER,
                    "protein": dish.get("protein_label", protein),
                }
                combo_recipes.append(rec)
                existing_names.add(dish["name"])
                added_fill += 1
                total_added += 1
                added_any = True
            # 校验是否达标
            if added + added_fill < need:
                print(f"  提示: {region}·{season} 仅补 {added + added_fill}/{need}")
            by_combo[(region, season)] = combo_recipes

    # 写回（保持原有顺序 + 追加）
    if added_any:
        out = []
        for region in ["华北", "东北", "华东", "华中", "华南", "西南", "西北", "港澳台"]:
            for season in seasons:
                out.extend(by_combo[(region, season)])
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
    return {"added": total_added, "by_combo": {k: len(v) for k, v in by_combo.items()}}


def _infer_dtype(a: Dict) -> str:
    name, method = a["name"], a["method"]
    if "粥" in name:
        return "粥品"
    if "面" in name or "饼" in name or "饭" in name or "云吞" in name:
        return "主食"
    if "汤" in name or "炖" in method or "煲" in method:
        return "炖汤"
    return "菜式"


if __name__ == "__main__":
    result = generate()
    print(f"新增优质蛋白食谱: {result['added']} 道")
    # 复核覆盖率（权威检测）
    import collections
    rr = json.load(open(OUTPUT_FILE, encoding="utf-8"))
    by = collections.defaultdict(lambda: [0, 0])
    for r in rr:
        by[(r["region"], r["season"])][1] += 1
        if has_protein_ingredient(r):
            by[(r["region"], r["season"])][0] += 1
    all_ok = True
    for k in sorted(by):
        p, t = by[k]
        ok = p >= 30
        all_ok = all_ok and ok
        print(f"  {k[0]}·{k[1]}: 蛋白 {p}/{t} ({p * 100 // t}%) {'✓' if ok else '✗'}")
    print("全部组合蛋白≥30:", all_ok, " 总计:", sum(v[0] for v in by.values()), "/", len(rr))
