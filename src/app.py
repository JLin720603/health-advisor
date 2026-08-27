#!/usr/bin/env python3
"""健康养生顾问App - FastAPI后端服务（完整版）

整合：语料加载、知识检索、健康顾问、体质辨识、
用户认证、电商平台、动态推荐、分销积分、管理员后台。
"""

import io
import json
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

import qrcode
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .admin import (
    admin_adjust_points, admin_create_bundle, admin_create_product,
    admin_delete_bundle, admin_delete_product, admin_get_stats,
    admin_get_user_detail, admin_list_bundles, admin_list_orders,
    admin_list_products, admin_list_users, admin_set_admin,
    admin_update_bundle, admin_update_order_status, admin_update_product,
    create_content_item, delete_content_item, get_content_item,
    get_content_list, list_content_categories, update_content_item,
)
from .auth import (
    check_login_status, create_login_qrcode, create_access_token,
    get_current_user, get_current_user_optional,
    get_user_downline, simulate_wechat_scan,
)
from .models import generate_invite_code
from .constitution import ConstitutionAssessment
from .corpus_loader import CorpusLoader
from .database import get_db, init_db
from .ecommerce import (
    add_to_cart, clear_cart, create_address, create_order,
    get_bundle, get_cart, get_order, get_product, get_product_categories,
    get_points_log, get_user_stats, list_addresses, list_bundles,
    list_orders, list_products, pay_order, remove_cart_item,
    update_cart_item, get_user_messages, get_unread_count,
    mark_message_read, mark_all_read, broadcast_message,
    update_order_shipping, admin_send_order_message,
)
from .health_advisor import HealthAdvisor
from .meal_planner import (
    generate_daily_menu,
    generate_week_menu,
    generate_regional_daily_menu,
    match_ingredients_to_products,
    _health_tea_score,
    _health_tea_matched,
    _get_season,
)
from .recommender import DynamicRecommender
from .search_engine import SearchEngine
from .geriatric import (
    enrich_geriatric,
    match_geriatric,
    product_health_cats,
    bundle_health_cats,
    DISEASE_GROUPS,
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
CORPUS_DIR = os.path.join(BASE_DIR, "corpus")

app = FastAPI(title="健康养生顾问", description="本机运行的健康知识查询、养生建议与电商平台", version="2.7.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# 初始化数据库
init_db()

# 初始化核心组件
corpus_loader = CorpusLoader(CORPUS_DIR)
corpus_loader.load()
search_engine = SearchEngine(corpus_loader)
health_advisor = HealthAdvisor(corpus_loader, search_engine)
constitution_assessment = ConstitutionAssessment()
recommender = DynamicRecommender(corpus_loader, search_engine)


# ==================== 请求模型 ====================

class SymptomCheckRequest(BaseModel):
    symptoms: List[str]

class ConstitutionAnswer(BaseModel):
    question_id: int
    answer: str

class ConstitutionSubmitRequest(BaseModel):
    answers: List[ConstitutionAnswer]

class AddCartRequest(BaseModel):
    product_id: Optional[int] = None
    bundle_id: Optional[int] = None
    quantity: int = 1

class UpdateCartRequest(BaseModel):
    quantity: int

class CreateOrderRequest(BaseModel):
    name: str
    phone: str
    province: str = ""
    city: str = ""
    district: str = ""
    detail: str = ""
    remark: str = ""

class AddressRequest(BaseModel):
    name: str
    phone: str
    province: str = ""
    city: str = ""
    district: str = ""
    detail: str = ""
    is_default: bool = False

class RecommendRequest(BaseModel):
    region: Optional[str] = None
    season: Optional[str] = None
    symptoms: Optional[List[str]] = None
    constitution: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = None
    use_profile: bool = True  # 是否自动使用用户Profile（登录时默认True）

class ProfileUpdateRequest(BaseModel):
    birthday: Optional[str] = None
    gender: Optional[str] = None
    region: Optional[str] = None
    constitution_type: Optional[str] = None

class ContentItemRequest(BaseModel):
    data: Dict[str, Any]

class ProductRequest(BaseModel):
    name: str
    category: str = "食材"
    description: str = ""
    price: float = 0
    original_price: float = 0
    unit: str = "份"
    image: str = ""
    stock: int = 999
    related_food_id: str = ""
    is_active: bool = True

class BundleRequest(BaseModel):
    name: str
    description: str = ""
    price: float = 0
    original_price: float = 0
    image: str = ""
    stock: int = 999
    items: List[Dict[str, Any]] = []
    related_recipe_id: str = ""
    is_active: bool = True

class OrderStatusRequest(BaseModel):
    status: str

class PointsAdjustRequest(BaseModel):
    points: int
    description: str

class AdminSetRequest(BaseModel):
    is_admin: bool


# ==================== 首页与基础 ====================

@app.get("/")
async def index():
    index_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "健康养生顾问API服务运行中", "docs": "/docs"}

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "健康养生顾问", "version": "2.7.0",
            "corpus_stats": corpus_loader.get_stats(), "total_records": corpus_loader.get_total_count()}

@app.get("/api/stats")
async def get_stats():
    return {"total": corpus_loader.get_total_count(), "by_category": corpus_loader.get_stats(), "categories": corpus_loader.get_all_categories()}

@app.get("/api/categories")
async def list_categories():
    return {"categories": corpus_loader.get_all_categories()}

@app.get("/api/daily-tip")
async def get_daily_tip():
    return health_advisor.get_daily_tip()


# ==================== 搜索 ====================

@app.get("/api/search")
async def search(q: str = Query(...), category: Optional[str] = None, limit: int = Query(20, ge=1, le=100)):
    categories = [category] if category else None
    results = search_engine.search(q, categories=categories, limit=limit)
    return {"query": q, "count": len(results), "results": results}

@app.get("/api/suggest")
async def suggest(q: str = Query(...), limit: int = Query(10, ge=1, le=50)):
    return {"query": q, "suggestions": search_engine.suggest(q, limit=limit)}


# ==================== 疾病与亚健康 ====================

@app.get("/api/diseases")
async def list_diseases(category: Optional[str] = None):
    diseases = corpus_loader.get_category("diseases")
    if category:
        diseases = [d for d in diseases if d.get("category") == category]
    return {"count": len(diseases), "diseases": diseases}

@app.get("/api/diseases/{disease_id}")
async def get_disease(disease_id: str):
    advice = health_advisor.get_disease_advice(disease_id)
    if not advice:
        raise HTTPException(status_code=404, detail=f"未找到ID为{disease_id}的疾病或亚健康状态")
    return advice

@app.get("/api/subhealth")
async def list_subhealth():
    subhealth = corpus_loader.get_category("subhealth")
    return {"count": len(subhealth), "subhealth": subhealth}

@app.post("/api/symptom-check")
async def symptom_check(request: SymptomCheckRequest):
    return health_advisor.symptom_check(request.symptoms)


# ==================== 食疗与食物 ====================

@app.get("/api/dietary-therapy")
async def list_dietary_therapy(category: Optional[str] = None, geriatric: Optional[str] = None):
    recipes = corpus_loader.get_category("dietary_therapy")
    if category:
        recipes = [r for r in recipes if r.get("category") == category]
    for r in recipes:
        enrich_geriatric(r)
    if geriatric:
        recipes = [r for r in recipes if geriatric in r["geriatric_diseases"]]
    return {"count": len(recipes), "recipes": recipes}

@app.get("/api/dietary-therapy/{recipe_id}")
async def get_dietary_therapy(recipe_id: str):
    # 地区食谱库的id以 rr_ 前缀标识，先从地区库查询
    from src.protein import has_quality_protein, protein_source_of
    if recipe_id.startswith("rr_"):
        regional = corpus_loader.get_category("regional_recipes") or []
        for r in regional:
            if r.get("id") == recipe_id:
                r = dict(r)
                r["has_protein"] = has_quality_protein(r)
                r["protein_source"] = r.get("protein") or protein_source_of(r.get("ingredients", []))
                return enrich_geriatric(r)
        raise HTTPException(status_code=404, detail=f"未找到ID为{recipe_id}的地区食谱")
    recipe = health_advisor.get_recipe_info(recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail=f"未找到ID为{recipe_id}的食疗方案")
    recipe = dict(recipe)
    recipe["has_protein"] = has_quality_protein(recipe)
    recipe["protein_source"] = protein_source_of(recipe.get("ingredients", []))
    return enrich_geriatric(recipe)

@app.get("/api/foods")
async def list_foods(category: Optional[str] = None, geriatric: Optional[str] = None):
    foods = corpus_loader.get_category("foods")
    if category:
        foods = [f for f in foods if f.get("category") == category]
    for f in foods:
        enrich_geriatric(f)
    if geriatric:
        foods = [f for f in foods if geriatric in f["geriatric_diseases"]]
    return {"count": len(foods), "foods": foods}

@app.get("/api/foods/{food_name}")
async def get_food(food_name: str):
    food = health_advisor.get_food_info(food_name)
    if not food:
        raise HTTPException(status_code=404, detail=f"未找到名为{food_name}的食物")
    return enrich_geriatric(food)


# ==================== 体质辨识 ====================

@app.get("/api/constitutions")
async def list_constitutions():
    constitutions = corpus_loader.get_category("constitutions")
    return {"count": len(constitutions), "constitutions": constitutions}

@app.get("/api/constitutions/{constitution_id}")
async def get_constitution(constitution_id: str):
    advice = health_advisor.get_constitution_advice(constitution_id)
    if not advice:
        raise HTTPException(status_code=404, detail=f"未找到ID为{constitution_id}的体质类型")
    return advice

@app.get("/api/constitution/questions")
async def get_constitution_questions():
    questions = constitution_assessment.get_all_questions()
    return {"count": len(questions), "questions": questions}

@app.post("/api/constitution/assess")
async def assess_constitution(request: ConstitutionSubmitRequest):
    answers = {a.question_id: a.answer for a in request.answers}
    return constitution_assessment.calculate_score(answers)


# ==================== 节气与预防 ====================

@app.get("/api/seasonal")
async def get_seasonal(season: Optional[str] = None):
    return health_advisor.get_seasonal_advice(season)

@app.get("/api/prevention")
async def list_prevention(geriatric: Optional[str] = None):
    prevention = corpus_loader.get_category("prevention")
    for p in prevention:
        enrich_geriatric(p)
    if geriatric:
        prevention = [p for p in prevention if geriatric in p["geriatric_diseases"]]
    return {"count": len(prevention), "prevention": prevention}


# ==================== 动态推荐 ====================

@app.get("/api/regions")
async def get_regions():
    return {"regions": recommender.get_all_regions(), "profiles": {k: v for k, v in recommender.__class__.__dict__.items() if k == 'REGION_PROFILES'}}

@app.get("/api/regions/{region}")
async def get_region_profile(region: str):
    profile = recommender.get_region_profile(region)
    if not profile:
        raise HTTPException(status_code=404, detail=f"不支持的地区: {region}")
    return profile

@app.post("/api/recommend")
async def dynamic_recommend(
    request: RecommendRequest,
    current_user: Any = Depends(get_current_user_optional),
):
    # 如果登录且开启use_profile，自动使用用户Profile数据
    region = request.region
    constitution = request.constitution
    age = request.age
    gender = request.gender

    if current_user and request.use_profile and current_user.profile_completed:
        if not region and current_user.region:
            region = current_user.region
        if not constitution and current_user.constitution_type:
            constitution = current_user.constitution_type
        if age is None and current_user.age is not None:
            age = current_user.age
        if not gender and current_user.gender:
            gender = current_user.gender

    result = recommender.recommend(
        region=region,
        season=request.season,
        symptoms=request.symptoms,
        constitution=constitution,
        age=age,
        gender=gender,
    )
    result["used_profile"] = bool(current_user and current_user.profile_completed and request.use_profile)
    return result


# ==================== 用户认证（模拟微信登录） ====================

@app.get("/api/auth/qrcode")
async def get_login_qrcode(invite: Optional[str] = None):
    ticket, qrcode_url = create_login_qrcode(invite)
    return {"ticket": ticket, "qrcode": qrcode_url, "expires_in": 300}

@app.get("/api/auth/status/{ticket}")
async def login_status(ticket: str):
    return check_login_status(ticket)

@app.post("/api/auth/scan/{ticket}")
async def wechat_scan_login(ticket: str, db: Session = Depends(get_db)):
    return simulate_wechat_scan(ticket, db)

@app.get("/api/auth/me")
async def get_my_info(current_user: Any = Depends(get_current_user)):
    return {"user": current_user.to_dict()}

@app.post("/api/auth/logout")
async def logout():
    return {"message": "已退出登录"}


# ==================== 电商 - 商品 ====================

@app.get("/api/shop/products")
async def shop_products(category: Optional[str] = None, keyword: Optional[str] = None, db: Session = Depends(get_db)):
    products = list_products(db, category, keyword)
    # 富化：健康功效分类（老年病/中医辩证 主分类 + 材料类型辅分类）
    for p in products:
        hc = product_health_cats(p.get("name", ""), p.get("description", ""))
        p["health_cats"] = hc["health_cats"]
        p["health_primary"] = hc["health_primary"]
    return {"products": products}

@app.get("/api/shop/health-categories")
async def shop_health_categories(db: Session = Depends(get_db)):
    """按老年病/中医辩证分类的商城商品与套装分组"""
    products = list_products(db, None, None)
    bundles = list_bundles(db, None)
    enriched = []
    for p in products:
        hc = product_health_cats(p.get("name", ""), p.get("description", ""))
        p["health_cats"] = hc["health_cats"]
        p["health_primary"] = hc["health_primary"]
        enriched.append(p)
    bundles_enriched = []
    for b in bundles:
        hc = bundle_health_cats(b.get("name", ""), b.get("description", ""),
                                [i.get("name", "") for i in b.get("items", [])])
        b["health_cats"] = hc["health_cats"]
        b["health_primary"] = hc["health_primary"]
        bundles_enriched.append(b)
    # 按疾病分组
    groups = []
    for d in DISEASE_GROUPS:
        prods = [p for p in enriched if d in p["health_cats"]]
        buns = [b for b in bundles_enriched if d in b["health_cats"]]
        if prods or buns:
            groups.append({
                "disease": d,
                "products": prods,
                "bundles": buns,
                "count": len(prods) + len(buns),
            })
    return {"groups": groups, "diseases": DISEASE_GROUPS}

@app.get("/api/shop/products/categories")
async def shop_product_categories(db: Session = Depends(get_db)):
    return {"categories": get_product_categories(db)}

@app.get("/api/shop/products/{product_id}")
async def shop_product_detail(product_id: int, db: Session = Depends(get_db)):
    product = get_product(db, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="商品不存在")
    hc = product_health_cats(product.get("name", ""), product.get("description", ""))
    product["health_cats"] = hc["health_cats"]
    product["health_primary"] = hc["health_primary"]
    for rb in product.get("related_bundles", []):
        bh = bundle_health_cats(rb.get("name", ""), rb.get("description", ""),
                                [i.get("name", "") for i in rb.get("items", [])])
        rb["health_cats"] = bh["health_cats"]
    return product

@app.get("/api/shop/bundles")
async def shop_bundles(recipe_id: Optional[str] = None, db: Session = Depends(get_db)):
    bundles = list_bundles(db, recipe_id)
    for b in bundles:
        hc = bundle_health_cats(b.get("name", ""), b.get("description", ""),
                                [i.get("name", "") for i in b.get("items", [])])
        b["health_cats"] = hc["health_cats"]
        b["health_primary"] = hc["health_primary"]
    return {"bundles": bundles}

@app.get("/api/shop/bundles/{bundle_id}")
async def shop_bundle_detail(bundle_id: int, db: Session = Depends(get_db)):
    bundle = get_bundle(db, bundle_id)
    if not bundle:
        raise HTTPException(status_code=404, detail="套装不存在")
    hc = bundle_health_cats(bundle.get("name", ""), bundle.get("description", ""),
                            [i.get("name", "") for i in bundle.get("items", [])])
    bundle["health_cats"] = hc["health_cats"]
    bundle["health_primary"] = hc["health_primary"]
    return bundle


# ==================== 电商 - 购物车 ====================

@app.get("/api/cart")
async def get_user_cart(current_user: Any = Depends(get_current_user), db: Session = Depends(get_db)):
    items = get_cart(db, current_user.id)
    total = round(sum(i.get("subtotal", 0) for i in items), 2)
    return {"items": items, "total": total, "count": len(items)}

@app.post("/api/cart")
async def add_cart_item(request: AddCartRequest, current_user: Any = Depends(get_current_user), db: Session = Depends(get_db)):
    if not request.product_id and not request.bundle_id:
        raise HTTPException(status_code=400, detail="必须指定商品或套装")
    return add_to_cart(db, current_user.id, request.product_id, request.bundle_id, request.quantity)

@app.put("/api/cart/{cart_item_id}")
async def update_cart(cart_item_id: int, request: UpdateCartRequest, current_user: Any = Depends(get_current_user), db: Session = Depends(get_db)):
    return update_cart_item(db, current_user.id, cart_item_id, request.quantity)

@app.delete("/api/cart/{cart_item_id}")
async def delete_cart_item(cart_item_id: int, current_user: Any = Depends(get_current_user), db: Session = Depends(get_db)):
    return remove_cart_item(db, current_user.id, cart_item_id)

@app.delete("/api/cart")
async def clear_user_cart(current_user: Any = Depends(get_current_user), db: Session = Depends(get_db)):
    return clear_cart(db, current_user.id)


# ==================== 电商 - 订单 ====================

@app.post("/api/orders")
async def create_user_order(request: CreateOrderRequest, current_user: Any = Depends(get_current_user), db: Session = Depends(get_db)):
    address_data = {
        "name": request.name, "phone": request.phone,
        "province": request.province, "city": request.city,
        "district": request.district, "detail": request.detail,
        "full_address": f"{request.province}{request.city}{request.district}{request.detail}",
    }
    # 首次购物时将收货地址同步到用户Profile
    if not current_user.default_shipping_name and request.name:
        current_user.default_shipping_name = request.name
        current_user.default_shipping_phone = request.phone
        current_user.default_shipping_address = address_data["full_address"]
        db.commit()
    return create_order(db, current_user.id, address_data, request.remark)

@app.post("/api/orders/{order_id}/pay")
async def pay_user_order(order_id: int, current_user: Any = Depends(get_current_user), db: Session = Depends(get_db)):
    return pay_order(db, current_user.id, order_id)

@app.get("/api/orders")
async def list_user_orders(status: Optional[str] = None, current_user: Any = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"orders": list_orders(db, current_user.id, status)}

@app.get("/api/orders/{order_id}")
async def get_user_order(order_id: int, current_user: Any = Depends(get_current_user), db: Session = Depends(get_db)):
    order = get_order(db, current_user.id, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")
    return order


# ==================== 用户中心 ====================

@app.get("/api/user/stats")
async def user_stats(current_user: Any = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_user_stats(db, current_user.id)

@app.get("/api/user/points")
async def user_points_log(limit: int = 50, current_user: Any = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"logs": get_points_log(db, current_user.id, limit), "total_points": current_user.total_points}

@app.get("/api/user/downline")
async def user_downline(current_user: Any = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"downline": get_user_downline(current_user.id, db)}

@app.get("/api/user/addresses")
async def list_user_addresses(current_user: Any = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"addresses": list_addresses(db, current_user.id)}

@app.post("/api/user/addresses")
async def create_user_address(request: AddressRequest, current_user: Any = Depends(get_current_user), db: Session = Depends(get_db)):
    return create_address(db, current_user.id, request.dict())

@app.get("/api/user/invite-qrcode")
async def get_invite_qrcode(current_user: Any = Depends(get_current_user)):
    """生成用户专属邀请二维码"""
    invite_url = f"http://127.0.0.1:8765/#/register?invite={current_user.invite_code}"
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(invite_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#2d8659", back_color="white")
    import base64
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    qrcode_data = base64.b64encode(buf.getvalue()).decode("utf-8")
    return {"invite_code": current_user.invite_code, "invite_url": invite_url, "qrcode": f"data:image/png;base64,{qrcode_data}"}


# ==================== 用户Profile ====================

@app.get("/api/user/profile")
async def get_user_profile(current_user: Any = Depends(get_current_user)):
    """获取当前用户的个人Profile"""
    return {
        "birthday": current_user.birthday,
        "gender": current_user.gender,
        "region": current_user.region,
        "constitution_type": current_user.constitution_type,
        "profile_completed": current_user.profile_completed,
        "age": current_user.age,
        "wechat_nickname": current_user.wechat_nickname,
        "wechat_avatar": current_user.wechat_avatar,
        "default_shipping_name": current_user.default_shipping_name,
        "default_shipping_phone": current_user.default_shipping_phone,
        "default_shipping_address": current_user.default_shipping_address,
    }

@app.put("/api/user/profile")
async def update_user_profile(
    request: ProfileUpdateRequest,
    current_user: Any = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """更新用户Profile（生日/性别/地区/体质），全部填写后标记为已完成"""
    if request.birthday is not None:
        current_user.birthday = request.birthday
    if request.gender is not None:
        current_user.gender = request.gender
    if request.region is not None:
        current_user.region = request.region
    if request.constitution_type is not None:
        current_user.constitution_type = request.constitution_type

    # 检查是否所有必填项都已填写
    if (current_user.birthday and current_user.gender and
            current_user.region and current_user.constitution_type):
        current_user.profile_completed = True

    db.commit()
    db.refresh(current_user)
    return {"message": "Profile已更新", "profile_completed": current_user.profile_completed, "user": current_user.to_dict()}


# 简化版体质辨识问卷（8题）
SIMPLIFIED_CONSTITUTION_QUESTIONS = [
    {"id": 1, "question": "您平时容易感到疲乏无力、气短懒言吗？", "type": "气虚质"},
    {"id": 2, "question": "您平时手脚发凉、怕冷，比一般人不耐寒吗？", "type": "阳虚质"},
    {"id": 3, "question": "您经常感到手脚心发热、口干咽燥吗？", "type": "阴虚质"},
    {"id": 4, "question": "您感觉身体沉重、腹部肥满松软吗？", "type": "痰湿质"},
    {"id": 5, "question": "您容易面部出油、生痤疮、口苦口干吗？", "type": "湿热质"},
    {"id": 6, "question": "您面色晦暗、容易有瘀斑、记忆力减退吗？", "type": "血瘀质"},
    {"id": 7, "question": "您情绪低落、容易焦虑抑郁、多愁善感吗？", "type": "气郁质"},
    {"id": 8, "question": "您容易过敏（花粉/食物/药物）吗？", "type": "特禀质"},
]

@app.get("/api/constitution/quick-questions")
async def get_simplified_constitution_questions():
    """获取简化版体质辨识问卷（8题）"""
    return {"questions": SIMPLIFIED_CONSTITUTION_QUESTIONS, "total": len(SIMPLIFIED_CONSTITUTION_QUESTIONS)}

@app.post("/api/constitution/quick-assess")
async def quick_constitution_assess(
    answers: Dict[str, Any],
    current_user: Any = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    """简化版体质测评，answers格式: {"1": "yes", "2": "no", ...}
    每题yes=该体质倾向+1，取最高分的体质类型"""
    scores = {}
    for q in SIMPLIFIED_CONSTITUTION_QUESTIONS:
        qid = str(q["id"])
        if answers.get(qid) == "yes":
            scores[q["type"]] = scores.get(q["type"], 0) + 1

    if not scores:
        constitution_type = "平和质"
    else:
        constitution_type = max(scores, key=scores.get)
        # 如果所有题都答no或只有1题yes，倾向平和质
        if max(scores.values()) <= 1:
            constitution_type = "平和质"

    # 如果已登录，自动保存到Profile
    if current_user:
        current_user.constitution_type = constitution_type
        # 检查Profile是否完成
        if (current_user.birthday and current_user.gender and
                current_user.region and current_user.constitution_type):
            current_user.profile_completed = True
        db.commit()
        db.refresh(current_user)

    return {
        "constitution_type": constitution_type,
        "scores": scores,
        "profile_completed": current_user.profile_completed if current_user else False,
    }


# ==================== 消息通知 ====================

@app.get("/api/messages")
async def list_messages(
    limit: int = 50,
    current_user: Any = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取用户消息列表"""
    messages = get_user_messages(db, current_user.id, limit)
    unread = get_unread_count(db, current_user.id)
    return {"messages": messages, "unread_count": unread}

@app.get("/api/messages/unread-count")
async def unread_count(
    current_user: Any = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取未读消息数"""
    return {"unread_count": get_unread_count(db, current_user.id)}

@app.put("/api/messages/{message_id}/read")
async def read_message(
    message_id: int,
    current_user: Any = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """标记单条消息为已读"""
    return mark_message_read(db, current_user.id, message_id)

@app.put("/api/messages/read-all")
async def read_all_messages(
    current_user: Any = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """全部标记为已读"""
    return mark_all_read(db, current_user.id)


# ==================== 今日食谱 ====================

@app.get("/api/calendar/today")
async def get_calendar_today(date_str: Optional[str] = None):
    """日历API：返回指定日期（默认今天）的节气、三候、农历、月相及养生建议

    供主页日历组件调用，让用户打开App即知当前时令、自然变化、身体感受与饮食调整。
    """
    from .calendar_util import get_current_solar_term, solar_to_lunar, get_moon_phase, get_season
    from datetime import date as date_cls, datetime as dt_cls

    if date_str:
        try:
            target = date_cls.fromisoformat(date_str)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"日期格式错误: {date_str}，应为YYYY-MM-DD")
    else:
        target = date_cls.today()

    # 农历
    lunar = solar_to_lunar(target)
    # 节气信息
    term = get_current_solar_term(target)
    # 节气知识库
    solar_terms = corpus_loader.get_category("solar_terms") or []
    term_record = None
    for st in solar_terms:
        if st.get("name") == term["name"]:
            term_record = st
            break
    # 匹配三候
    sanhou = None
    if term_record and term_record.get("sanhou"):
        idx = term["sanhou_index"] - 1
        if 0 <= idx < len(term_record["sanhou"]):
            sanhou = term_record["sanhou"][idx]

    # 阴历月份养生知识
    lunar_calendar = corpus_loader.get_category("lunar_calendar") or []
    month_record = None
    for lr in lunar_calendar:
        if lr.get("lunar_month") == lunar["month"]:
            month_record = lr
            break

    # 月相养生知识
    tcm_theory = corpus_loader.get_category("tcm_theory") or []
    moon_phases = tcm_theory.get("moon_phases", []) if isinstance(tcm_theory, dict) else []
    phase = get_moon_phase(lunar["day"])
    phase_record = None
    for mp in moon_phases:
        if mp.get("phase") == phase:
            phase_record = mp
            break

    return {
        "date": target.isoformat(),
        "weekday": target.strftime("%A"),
        "season": get_season(target.month),
        "lunar": lunar,
        "solar_term": {
            "name": term["name"],
            "date": term["date"],
            "days_into_term": term["days_into_term"],
            "sanhou_index": term["sanhou_index"],
            "sanhou_period": term["sanhou_period"],
            "sanhou_name": sanhou["name"] if sanhou else "",
            "sanhou_desc": sanhou["description"] if sanhou else "",
            "nature_change": term_record.get("nature_change", "") if term_record else "",
            "body_feel": term_record.get("body_feel", "") if term_record else "",
            "dietary_advice": term_record.get("dietary_advice", "") if term_record else "",
            "life_advice": term_record.get("life_advice", "") if term_record else "",
            "taboo": term_record.get("taboo", "") if term_record else "",
            "next_term": term["next_term"],
        },
        "moon_phase": {
            "name": phase,
            "lunar_day": lunar["day"],
            "advice": phase_record.get("health_advice", "") if phase_record else "",
            "effect": phase_record.get("moon_effect", "") if phase_record else "",
        },
        "month_health": {
            "name": month_record.get("name", "") if month_record else "",
            "body_effect": month_record.get("body_effect", "") if month_record else "",
            "dietary_advice": month_record.get("dietary_advice", "") if month_record else "",
            "life_advice": month_record.get("life_advice", "") if month_record else "",
        } if month_record else None,
    }


@app.get("/api/calendar/solar-terms")
async def get_solar_terms():
    """返回全部24节气知识库（含三候/物候/饮食/起居/禁忌）"""
    solar_terms = corpus_loader.get_category("solar_terms") or []
    return {"count": len(solar_terms), "solar_terms": solar_terms}


@app.get("/api/calendar/lunar-calendar")
async def get_lunar_calendar():
    """返回农历十二月养生知识库"""
    lunar_calendar = corpus_loader.get_category("lunar_calendar") or []
    return {"count": len(lunar_calendar), "lunar_calendar": lunar_calendar}


@app.get("/api/calendar/tcm-theory")
async def get_tcm_theory():
    """返回中医养生/治未病理论库（含五运六气/治未病/阴阳五行/气血阴阳/月相）"""
    tcm_theory = corpus_loader.get_category("tcm_theory") or []
    return tcm_theory


@app.get("/api/today/meals")
async def get_today_meals(
    current_user: Any = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    """根据用户Profile和当前季节，推荐一日三餐食谱（含主要食材关联）"""
    from .models import Product

    season = None
    constitution = current_user.constitution_type if current_user else ""
    age = current_user.age if current_user else None
    gender = current_user.gender if current_user else ""
    region = current_user.region if current_user else ""
    used_profile = current_user is not None and current_user.profile_completed

    # 获取食疗语料
    recipe_data = corpus_loader.get_category("dietary_therapy") or []
    regional_recipes = corpus_loader.get_category("regional_recipes") or []
    health_teas = corpus_loader.get_category("health_teas") or []

    # 生成今日菜单：有地区信息时优先使用地区×时令食谱库
    if regional_recipes and region:
        menu = generate_regional_daily_menu(
            regional_recipes, region=region, season=season,
            constitution=constitution, age=age, gender=gender,
            health_teas=health_teas,
        )
    else:
        menu = generate_daily_menu(
            recipe_data, season=season, constitution=constitution,
            age=age, gender=gender,
        )

    # 获取产品列表，匹配食材
    products = db.query(Product).filter(Product.is_active == True).all()
    product_dicts = [p.to_dict() for p in products]
    # 新格式：食材是dict含name/used_in，提取name列表做匹配
    ing_list = [i["name"] if isinstance(i, dict) else i for i in menu["today_ingredients"]]
    ingredient_matches = match_ingredients_to_products(ing_list, product_dicts)
    # 合并used_in信息
    for i, match in enumerate(ingredient_matches):
        if isinstance(menu["today_ingredients"][i], dict):
            match["used_in"] = menu["today_ingredients"][i].get("used_in", "")
            match["meal_name"] = menu["today_ingredients"][i].get("meal_name", "")
        hc = product_health_cats(match.get("product_name", ""), "")
        match["health_cats"] = hc["health_cats"]

    # 富化老年病关联：每餐 + 茶饮
    for meal_key in ("breakfast", "lunch", "dinner", "tea"):
        meal = (menu["meals"] or {}).get(meal_key)
        if meal:
            enrich_geriatric(meal)

    return {
        "date": menu["date"],
        "weekday": menu["weekday"],
        "season": menu["season"],
        "region": region,
        "constitution": menu["constitution"],
        "age": menu["age"],
        "age_group": menu["age_group"],
        "gender": menu["gender"],
        "used_profile": used_profile,
        "meals": menu["meals"],
        "today_ingredients": ingredient_matches,
        "protein_sources": menu.get("protein_sources", []),
        "protein_tip": menu.get("protein_tip", ""),
    }


@app.get("/api/recipes/regional")
async def get_regional_recipes(
    region: str = "",
    season: str = "",
    symptom: str = "",
    dish_type: str = "",
    keyword: str = "",
    geriatric: str = "",
    limit: int = 50,
):
    """按地区/时令/症状/类型/老年病浏览地区×时令食谱库

    每个地区×时令含50道，支持症状、菜品类型、关键词、老年病筛选。
    """
    recipes = corpus_loader.get_category("regional_recipes") or []
    result = []
    for r in recipes:
        if region and r.get("region") != region:
            continue
        if season and r.get("season") != season:
            continue
        if symptom and not any(symptom in s for s in r.get("suitable_for", [])):
            continue
        if dish_type and r.get("type") != dish_type:
            continue
        if keyword and keyword not in r.get("name", "") and keyword not in "".join(r.get("ingredients", [])):
            continue
        if geriatric:
            enrich_geriatric(r)
            if geriatric not in r.get("geriatric_diseases", []):
                continue
        result.append(r)
        if len(result) >= limit:
            break
    # 富化老年病关联（供前端展示）
    from src.protein import has_quality_protein, protein_source_of
    for r in result:
        enrich_geriatric(r)
        r["has_protein"] = has_quality_protein(r)
        r["protein_source"] = r.get("protein") or protein_source_of(r.get("ingredients", []))
    # 统计信息
    from collections import Counter
    total = len(corpus_loader.get_category("regional_recipes") or [])
    region_count = Counter(r.get("region") for r in corpus_loader.get_category("regional_recipes") or [])
    return {
        "total": total,
        "region_breakdown": dict(region_count),
        "count": len(result),
        "recipes": result,
    }


@app.get("/api/recipes/regional/meta")
async def get_regional_recipes_meta():
    """返回地区食谱库的地区/时令/类型/症状维度信息"""
    recipes = corpus_loader.get_category("regional_recipes") or []
    from collections import Counter
    regions = sorted(set(r.get("region") for r in recipes))
    seasons = sorted(set(r.get("season") for r in recipes), key=lambda s: ["春季", "夏季", "秋季", "冬季"].index(s))
    types = sorted(set(r.get("type") for r in recipes))
    symptoms = sorted(set(s for r in recipes for s in r.get("suitable_for", [])))
    return {
        "regions": regions,
        "seasons": seasons,
        "dish_types": types,
        "symptoms": symptoms,
        "total": len(recipes),
    }


@app.get("/api/today/week")
async def get_week_meals(
    current_user: Any = Depends(get_current_user_optional),
):
    """生成未来7天食谱预览（每日不重样）"""
    constitution = current_user.constitution_type if current_user else ""
    age = current_user.age if current_user else None
    gender = current_user.gender if current_user else ""
    region = current_user.region if current_user else ""

    recipe_data = corpus_loader.get_category("dietary_therapy") or []
    regional_recipes = corpus_loader.get_category("regional_recipes") or []
    health_teas = corpus_loader.get_category("health_teas") or []

    # 有地区信息且地区食谱库可用时，逐日生成地区×时令菜单（保证不重样）
    from datetime import timedelta
    if regional_recipes and region:
        week = []
        used_tea_names = set()  # 一周内茶饮不重样
        from datetime import date as _date
        today = _date.today()
        for d in range(7):
            day_menu = generate_regional_daily_menu(
                regional_recipes, region=region, season=None,
                constitution=constitution, age=age, gender=gender,
                target_date=today + timedelta(days=d),
                health_teas=health_teas,
                used_tea_names=used_tea_names,
            )
            week.append(day_menu)
    else:
        week = generate_week_menu(recipe_data, constitution=constitution, age=age, gender=gender)

    # 简化返回（只返回每餐名称）
    simplified = []
    for day in week:
        simplified.append({
            "date": day["date"],
            "weekday": day["weekday"],
            "breakfast": day["meals"]["breakfast"]["name"] if day["meals"]["breakfast"] else "",
            "lunch": day["meals"]["lunch"]["name"] if day["meals"]["lunch"] else "",
            "dinner": day["meals"]["dinner"]["name"] if day["meals"]["dinner"] else "",
            "snack": day["meals"].get("tea", {}).get("name", "") if day["meals"].get("tea") else "",
        })
    return {"week": simplified}


@app.get("/api/tea/daily")
async def get_daily_tea(
    current_user: Any = Depends(get_current_user_optional),
):
    """今日养生茶（每天一款）：与三餐菜单茶饮保持一致，含完整做法。

    直接复用 generate_regional_daily_menu 的茶饮槽，保证"今日菜单里的茶"
    与"今日养生茶专区"是同一款，避免重复/冲突。
    """
    from datetime import date as _date

    constitution = current_user.constitution_type if current_user else ""
    age = current_user.age if current_user else None
    gender = current_user.gender if current_user else ""
    region = current_user.region if current_user else ""
    season = _get_season(_date.today())

    health_teas = corpus_loader.get_category("health_teas") or []
    regional_recipes = corpus_loader.get_category("regional_recipes") or []
    tea_dict = None
    if regional_recipes and region and health_teas:
        menu = generate_regional_daily_menu(
            regional_recipes, region=region, season=season,
            constitution=constitution, age=age, gender=gender,
            health_teas=health_teas,
            target_date=_date.today(),
        )
        tea_dict = (menu.get("meals") or {}).get("tea") or {}
    if not tea_dict:
        # 回退：未登录/无地区时按当前时令直接推荐一款
        pool = [t for t in health_teas if t.get("season") == season] or health_teas
        if pool:
            import random as _random
            rng = _random.Random(int(_date.today().strftime("%Y%m%d")))
            scored = [(_health_tea_score(t, season, constitution), t) for t in pool[:12]]
            weights = [8 if _health_tea_matched(t, constitution) else 1 for _, t in scored]
            tea = rng.choices(scored, weights=weights, k=1)[0][1]
            tea_dict = tea

    if not tea_dict:
        return {"tea": None, "season": season, "region": region}

    return {
        "date": _date.today().strftime("%Y-%m-%d"),
        "season": season,
        "region": region,
        "constitution": constitution,
        "tea": {
            "id": tea_dict.get("id", ""),
            "name": tea_dict.get("name", ""),
            "ingredients": tea_dict.get("ingredients", []),
            "method": tea_dict.get("method", ""),
            "efficacy": tea_dict.get("efficacy", ""),
            "suitable_for": tea_dict.get("suitable_for", []),
            "taboo": tea_dict.get("taboo", []),
            "region": tea_dict.get("region", region),
            "nature": tea_dict.get("nature", ""),
            "geriatric_diseases": match_geriatric(tea_dict) and [m["disease"] for m in match_geriatric(tea_dict)] or [],
            "geriatric": match_geriatric(tea_dict),
        },
    }


@app.get("/api/tea/list")
async def get_tea_list(
    region: str = "",
    season: str = "",
    symptom: str = "",
    keyword: str = "",
    geriatric: str = "",
    limit: int = 30,
):
    """按地区/时令/症状/老年病/关键词浏览养生茶饮语料库"""
    teas = corpus_loader.get_category("health_teas") or []
    result = []
    for t in teas:
        if region and t.get("region") != region:
            continue
        if season and t.get("season") != season:
            continue
        if symptom:
            tags = " ".join(t.get("suitable_for", [])) + " " + t.get("efficacy", "")
            if symptom not in tags:
                continue
        if geriatric:
            enrich_geriatric(t)
            if geriatric not in t.get("geriatric_diseases", []):
                continue
        if keyword and keyword not in t.get("name", "") + "".join(t.get("ingredients", [])):
            continue
        enrich_geriatric(t)
        result.append(t)
    # 去重：同一组合内同名只保留一道
    seen, uniq = set(), []
    for t in result:
        key = (t.get("region"), t.get("season"), t.get("name"))
        if key in seen:
            continue
        seen.add(key)
        uniq.append(t)
    return {"total": len(uniq), "teas": uniq[:limit], "limit": limit}


# ==================== 二维码分享 ====================

@app.get("/api/share/qrcode")
async def get_share_qrcode(url: str = Query(...), title: Optional[str] = None):
    """生成任意页面的分享二维码"""
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#2d8659", back_color="white")
    import base64
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    qrcode_data = base64.b64encode(buf.getvalue()).decode("utf-8")
    return {"url": url, "title": title, "qrcode": f"data:image/png;base64,{qrcode_data}"}


# ==================== 管理员后台 ====================

def require_admin(current_user: Any = Depends(get_current_user)):
    """管理员权限校验"""
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return current_user

@app.get("/api/admin/stats")
async def admin_stats(db: Session = Depends(get_db), admin: Any = Depends(require_admin)):
    return admin_get_stats(db)

# 内容管理
@app.get("/api/admin/content/categories")
async def admin_content_categories(admin: Any = Depends(require_admin)):
    return list_content_categories()

@app.get("/api/admin/content/{category}")
async def admin_content_list(category: str, admin: Any = Depends(require_admin)):
    return {"items": get_content_list(category)}

@app.get("/api/admin/content/{category}/{item_id}")
async def admin_content_detail(category: str, item_id: str, admin: Any = Depends(require_admin)):
    item = get_content_item(category, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="内容不存在")
    return item

@app.post("/api/admin/content/{category}")
async def admin_content_create(category: str, request: ContentItemRequest, admin: Any = Depends(require_admin)):
    return create_content_item(category, request.data)

@app.put("/api/admin/content/{category}/{item_id}")
async def admin_content_update(category: str, item_id: str, request: ContentItemRequest, admin: Any = Depends(require_admin)):
    return update_content_item(category, item_id, request.data)

@app.delete("/api/admin/content/{category}/{item_id}")
async def admin_content_delete(category: str, item_id: str, admin: Any = Depends(require_admin)):
    return delete_content_item(category, item_id)

# 商品管理
@app.get("/api/admin/products")
async def admin_products(db: Session = Depends(get_db), admin: Any = Depends(require_admin)):
    return {"products": admin_list_products(db)}

@app.post("/api/admin/products")
async def admin_create_product_api(request: ProductRequest, db: Session = Depends(get_db), admin: Any = Depends(require_admin)):
    return admin_create_product(db, request.dict())

@app.put("/api/admin/products/{product_id}")
async def admin_update_product_api(product_id: int, request: ProductRequest, db: Session = Depends(get_db), admin: Any = Depends(require_admin)):
    return admin_update_product(db, product_id, request.dict())

@app.delete("/api/admin/products/{product_id}")
async def admin_delete_product_api(product_id: int, db: Session = Depends(get_db), admin: Any = Depends(require_admin)):
    return admin_delete_product(db, product_id)

# 套装管理
@app.get("/api/admin/bundles")
async def admin_bundles(db: Session = Depends(get_db), admin: Any = Depends(require_admin)):
    return {"bundles": admin_list_bundles(db)}

@app.post("/api/admin/bundles")
async def admin_create_bundle_api(request: BundleRequest, db: Session = Depends(get_db), admin: Any = Depends(require_admin)):
    return admin_create_bundle(db, request.dict())

@app.put("/api/admin/bundles/{bundle_id}")
async def admin_update_bundle_api(bundle_id: int, request: BundleRequest, db: Session = Depends(get_db), admin: Any = Depends(require_admin)):
    return admin_update_bundle(db, bundle_id, request.dict())

@app.delete("/api/admin/bundles/{bundle_id}")
async def admin_delete_bundle_api(bundle_id: int, db: Session = Depends(get_db), admin: Any = Depends(require_admin)):
    return admin_delete_bundle(db, bundle_id)

# 订单管理
@app.get("/api/admin/orders")
async def admin_orders(status: Optional[str] = None, db: Session = Depends(get_db), admin: Any = Depends(require_admin)):
    return {"orders": admin_list_orders(db, status)}

@app.put("/api/admin/orders/{order_id}/status")
async def admin_order_status(order_id: int, request: OrderStatusRequest, db: Session = Depends(get_db), admin: Any = Depends(require_admin)):
    return admin_update_order_status(db, order_id, request.status)

# 用户管理
@app.get("/api/admin/users")
async def admin_users(keyword: Optional[str] = None, db: Session = Depends(get_db), admin: Any = Depends(require_admin)):
    return {"users": admin_list_users(db, keyword)}

@app.get("/api/admin/users/{user_id}")
async def admin_user_detail(user_id: int, db: Session = Depends(get_db), admin: Any = Depends(require_admin)):
    return admin_get_user_detail(db, user_id)

@app.post("/api/admin/users/{user_id}/points")
async def admin_adjust_user_points(user_id: int, request: PointsAdjustRequest, db: Session = Depends(get_db), admin: Any = Depends(require_admin)):
    return admin_adjust_points(db, user_id, request.points, request.description)

@app.put("/api/admin/users/{user_id}/admin")
async def admin_set_user_admin(user_id: int, request: AdminSetRequest, db: Session = Depends(get_db), admin: Any = Depends(require_admin)):
    return admin_set_admin(db, user_id, request.is_admin)

# 订单物流管理
class ShippingUpdateRequest(BaseModel):
    tracking_number: Optional[str] = None
    shipping_company: Optional[str] = None
    admin_note: Optional[str] = None
    status: Optional[str] = None

@app.put("/api/admin/orders/{order_id}/shipping")
async def admin_update_shipping(
    order_id: int,
    request: ShippingUpdateRequest,
    db: Session = Depends(get_db),
    admin: Any = Depends(require_admin),
):
    """管理员更新订单物流信息（运单号、物流公司、状态、备注）"""
    return update_order_shipping(
        db, order_id,
        tracking_number=request.tracking_number or "",
        shipping_company=request.shipping_company or "",
        admin_note=request.admin_note or "",
        status=request.status,
    )

class OrderMessageRequest(BaseModel):
    title: str
    content: str

@app.post("/api/admin/orders/{order_id}/message")
async def admin_send_order_msg(
    order_id: int,
    request: OrderMessageRequest,
    db: Session = Depends(get_db),
    admin: Any = Depends(require_admin),
):
    """管理员针对订单给用户发消息"""
    return admin_send_order_message(db, order_id, request.title, request.content)

# 广播消息
class BroadcastRequest(BaseModel):
    type: str = "promotion"  # promotion/system
    title: str
    content: str

@app.post("/api/admin/broadcast")
async def admin_broadcast(
    request: BroadcastRequest,
    db: Session = Depends(get_db),
    admin: Any = Depends(require_admin),
):
    """管理员广播消息给所有用户"""
    return broadcast_message(db, request.type, request.title, request.content)


# ==================== 静态文件 ====================

if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def main():
    import uvicorn
    uvicorn.run("src.app:app", host="127.0.0.1", port=8765, reload=True)


if __name__ == "__main__":
    main()
