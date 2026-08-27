#!/usr/bin/env python3
"""数据库种子脚本 - 初始化商品、套装和管理员账号"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.database import SessionLocal, init_db
from src.models import User, Product, ProductBundle


def seed_products(db):
    """种子商品数据"""
    products = [
        {"name": "宁夏枸杞", "category": "滋补食材", "description": "宁夏中宁特级枸杞，粒大饱满，色泽红润，甘甜醇厚。滋补肝肾，益精明目。", "price": 39.9, "original_price": 59.9, "unit": "250g/袋", "stock": 500, "related_food_id": "f_003", "sales": 1280},
        {"name": "新疆红枣", "category": "滋补食材", "description": "新疆若羌灰枣，肉厚核小，香甜软糯。补中益气，养血安神。", "price": 29.9, "original_price": 45.0, "unit": "500g/袋", "stock": 800, "related_food_id": "f_002", "sales": 2150},
        {"name": "铁棍山药", "category": "滋补食材", "description": "河南焦作铁棍山药，粉糯香甜，健脾益胃。", "price": 35.0, "original_price": 48.0, "unit": "500g/份", "stock": 300, "related_food_id": "f_001", "sales": 860},
        {"name": "东北黑木耳", "category": "菌菇干货", "description": "东北长白山椴木黑木耳，肉厚无根，泡发率高。补气养血，润肺止咳。", "price": 45.0, "original_price": 68.0, "unit": "200g/袋", "stock": 400, "related_food_id": "f_007", "sales": 1560},
        {"name": "即食燕麦片", "category": "五谷杂粮", "description": "澳洲进口燕麦，高纤维高蛋白，降脂降糖。", "price": 25.0, "original_price": 35.0, "unit": "500g/袋", "stock": 600, "related_food_id": "f_006", "sales": 3200},
        {"name": "熟黑芝麻", "category": "五谷杂粮", "description": "精选黑芝麻，低温烘焙，香气浓郁。补肝肾，益精血，润肠燥。", "price": 32.0, "original_price": 45.0, "unit": "300g/罐", "stock": 350, "related_food_id": "", "sales": 980},
        {"name": "云南核桃", "category": "坚果干货", "description": "云南薄皮核桃，果仁饱满，香脆可口。补肾固精，温肺定喘。", "price": 48.0, "original_price": 68.0, "unit": "500g/袋", "stock": 450, "related_food_id": "f_010", "sales": 1680},
        {"name": "海带干", "category": "海产干货", "description": "福建霞浦海带干，叶片宽厚，泡发率高。软坚散结，利水消肿。", "price": 18.0, "original_price": 28.0, "unit": "250g/袋", "stock": 700, "related_food_id": "f_008", "sales": 1120},
        {"name": "宁夏决明子", "category": "中药材", "description": "宁夏决明子，颗粒饱满，清肝明目，润肠通便。", "price": 22.0, "original_price": 32.0, "unit": "300g/罐", "stock": 500, "related_food_id": "", "sales": 760},
        {"name": "金银花", "category": "中药材", "description": "河南封丘金银花，花蕾饱满，清热解毒，疏散风热。", "price": 35.0, "original_price": 50.0, "unit": "100g/罐", "stock": 400, "related_food_id": "", "sales": 890},
        {"name": "玫瑰花茶", "category": "花草茶", "description": "山东平阴玫瑰花茶，花型完整，香气馥郁。疏肝理气，活血调经。", "price": 28.0, "original_price": 42.0, "unit": "80g/罐", "stock": 550, "related_food_id": "", "sales": 1450},
        {"name": "莲子", "category": "滋补食材", "description": "湖南湘潭白莲子，去芯磨皮，粉糯易煮。养心安神，健脾止泻。", "price": 38.0, "original_price": 55.0, "unit": "300g/袋", "stock": 380, "related_food_id": "", "sales": 1050},
        {"name": "百合干", "category": "滋补食材", "description": "兰州甜百合干，片大肉厚，甘甜粉糯。养阴润肺，清心安神。", "price": 42.0, "original_price": 58.0, "unit": "250g/袋", "stock": 320, "related_food_id": "", "sales": 920},
        {"name": "薏米", "category": "五谷杂粮", "description": "贵州小薏米，颗粒饱满，健脾利湿，清热排脓。", "price": 20.0, "original_price": 30.0, "unit": "500g/袋", "stock": 600, "related_food_id": "", "sales": 1380},
        {"name": "当归", "category": "中药材", "description": "甘肃岷县当归，油性足，香气浓。补血活血，调经止痛。", "price": 45.0, "original_price": 65.0, "unit": "200g/袋", "stock": 280, "related_food_id": "", "sales": 680},
        {"name": "黄芪", "category": "中药材", "description": "内蒙古黄芪，条直质坚，粉性足。补气升阳，固表止汗。", "price": 38.0, "original_price": 55.0, "unit": "250g/袋", "stock": 350, "related_food_id": "", "sales": 820},
    ]

    count = 0
    for p in products:
        existing = db.query(Product).filter(Product.name == p["name"]).first()
        if not existing:
            product = Product(**p)
            db.add(product)
            count += 1
    db.commit()
    print(f"  新增商品: {count} 个")


def seed_bundles(db):
    """种子套装数据（食谱汤包）"""
    bundles = [
        {
            "name": "四神汤汤包",
            "description": "茯苓、山药、莲子、芡实四味食材搭配，健脾祛湿，养心安神。适合脾虚湿盛、食欲不振、疲劳乏力人群。",
            "price": 35.0, "original_price": 48.0, "stock": 200, "sales": 560,
            "items": [{"product_id": 3, "quantity": 1, "name": "铁棍山药"}, {"product_id": 12, "quantity": 1, "name": "莲子"}, {"product_id": 14, "quantity": 1, "name": "薏米"}],
            "related_recipe_id": "dt_001",
        },
        {
            "name": "银耳莲子羹汤包",
            "description": "银耳、莲子、红枣搭配，滋阴润肺，养心安神。适合肺燥干咳、心烦失眠、皮肤干燥人群。",
            "price": 28.0, "original_price": 38.0, "stock": 250, "sales": 780,
            "items": [{"product_id": 12, "quantity": 1, "name": "莲子"}, {"product_id": 13, "quantity": 1, "name": "百合干"}, {"product_id": 2, "quantity": 1, "name": "新疆红枣"}],
            "related_recipe_id": "dt_002",
        },
        {
            "name": "当归生姜羊肉汤料包",
            "description": "当归、生姜搭配，温阳散寒，补血调经。适合阳虚怕冷、手脚冰凉、血虚痛经人群。",
            "price": 32.0, "original_price": 45.0, "stock": 180, "sales": 420,
            "items": [{"product_id": 15, "quantity": 1, "name": "当归"}],
            "related_recipe_id": "dt_003",
        },
        {
            "name": "红豆薏米粥料包",
            "description": "红豆、薏米搭配，健脾利湿，消肿解毒。适合湿气重、水肿、皮肤油腻、大便黏腻人群。",
            "price": 18.0, "original_price": 25.0, "stock": 400, "sales": 1250,
            "items": [{"product_id": 14, "quantity": 1, "name": "薏米"}],
            "related_recipe_id": "dt_004",
        },
        {
            "name": "黄芪枸杞乌鸡汤料包",
            "description": "黄芪、枸杞、红枣搭配，补气养血，滋补肝肾。适合气血两虚、疲劳乏力、面色苍白、产后体虚人群。",
            "price": 42.0, "original_price": 58.0, "stock": 200, "sales": 680,
            "items": [{"product_id": 16, "quantity": 1, "name": "黄芪"}, {"product_id": 1, "quantity": 1, "name": "宁夏枸杞"}, {"product_id": 2, "quantity": 1, "name": "新疆红枣"}],
            "related_recipe_id": "dt_005",
        },
        {
            "name": "酸枣仁粥料包",
            "description": "酸枣仁、粳米搭配，养心安神，敛汗生津。适合失眠多梦、心悸健忘、体虚多汗、神经衰弱人群。",
            "price": 25.0, "original_price": 35.0, "stock": 220, "sales": 540,
            "items": [],
            "related_recipe_id": "dt_008",
        },
        {
            "name": "黑芝麻核桃糊料包",
            "description": "黑芝麻、核桃仁、糯米粉搭配，补肝肾，益精血，健脑乌发。适合肝肾不足、头晕耳鸣、须发早白、记忆力下降人群。",
            "price": 38.0, "original_price": 52.0, "stock": 280, "sales": 890,
            "items": [{"product_id": 6, "quantity": 1, "name": "熟黑芝麻"}, {"product_id": 7, "quantity": 1, "name": "云南核桃"}],
            "related_recipe_id": "dt_010",
        },
    ]

    count = 0
    for b in bundles:
        existing = db.query(ProductBundle).filter(ProductBundle.name == b["name"]).first()
        if not existing:
            items = b.pop("items")
            bundle = ProductBundle(**b)
            bundle.items = items
            db.add(bundle)
            count += 1
    db.commit()
    print(f"  新增套装: {count} 个")


def seed_admin(db):
    """创建管理员账号"""
    admin = db.query(User).filter(User.is_admin == True).first()
    if not admin:
        admin = User(
            openid="admin_openid_001",
            nickname="管理员",
            avatar="",
            invite_code="ADMIN01",
            is_admin=True,
        )
        db.add(admin)
        db.commit()
        print(f"  管理员账号已创建，邀请码: ADMIN01")
    else:
        print(f"  管理员账号已存在，ID: {admin.id}")


def main():
    print("开始初始化数据库...")
    init_db()
    db = SessionLocal()
    try:
        seed_products(db)
        seed_bundles(db)
        seed_admin(db)
        print("数据库初始化完成！")
    finally:
        db.close()


if __name__ == "__main__":
    main()
