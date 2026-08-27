#!/usr/bin/env python3
"""健康养生顾问 v2.0 新功能测试

覆盖：认证、电商、推荐引擎、用户中心、分销积分、管理后台
"""

import json
import os
import sys
import tempfile
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from src.app import app
from src.database import SessionLocal, init_db
from src.models import User, Product, ProductBundle, Order, PointsLog, ReferralRelation


client = TestClient(app)


# ==================== 辅助函数 ====================

def create_test_user(invite_code=None):
    """创建测试用户并返回token和user信息"""
    r = client.get(f"/api/auth/qrcode?invite={invite_code or ''}")
    assert r.status_code == 200
    ticket = r.json()["ticket"]
    r2 = client.post(f"/api/auth/scan/{ticket}")
    assert r2.status_code == 200
    data = r2.json()
    return data["token"], data["user"]


def create_admin_user():
    """创建管理员用户（直接设置is_admin=True）"""
    token, user = create_test_user()
    db = SessionLocal()
    u = db.query(User).filter(User.id == user["id"]).first()
    u.is_admin = True
    db.commit()
    db.close()
    return token, user


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


# ==================== 认证模块测试 ====================

class TestAuth:
    def test_get_login_qrcode(self):
        r = client.get("/api/auth/qrcode")
        assert r.status_code == 200
        data = r.json()
        assert "ticket" in data
        assert "qrcode" in data
        assert data["expires_in"] == 300

    def test_get_login_qrcode_with_invite(self):
        r = client.get("/api/auth/qrcode?invite=TEST123")
        assert r.status_code == 200
        assert "ticket" in r.json()

    def test_simulate_wechat_scan(self):
        r = client.get("/api/auth/qrcode")
        ticket = r.json()["ticket"]
        r2 = client.post(f"/api/auth/scan/{ticket}")
        assert r2.status_code == 200
        data = r2.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["id"] > 0
        assert data["user"]["invite_code"]

    def test_login_status_pending(self):
        r = client.get("/api/auth/qrcode")
        ticket = r.json()["ticket"]
        r2 = client.get(f"/api/auth/status/{ticket}")
        assert r2.status_code == 200
        assert r2.json()["status"] == "pending"

    def test_login_status_confirmed(self):
        r = client.get("/api/auth/qrcode")
        ticket = r.json()["ticket"]
        client.post(f"/api/auth/scan/{ticket}")
        r2 = client.get(f"/api/auth/status/{ticket}")
        assert r2.status_code == 200
        assert r2.json()["status"] == "confirmed"

    def test_get_current_user(self):
        token, user = create_test_user()
        r = client.get("/api/auth/me", headers=auth_header(token))
        assert r.status_code == 200
        assert r.json()["user"]["id"] == user["id"]

    def test_get_current_user_no_token(self):
        r = client.get("/api/auth/me")
        assert r.status_code == 401

    def test_logout(self):
        r = client.post("/api/auth/logout")
        assert r.status_code == 200


# ==================== 电商模块测试 ====================

class TestEcommerce:
    def test_list_products(self):
        r = client.get("/api/shop/products")
        assert r.status_code == 200
        products = r.json()["products"]
        assert len(products) >= 16

    def test_list_products_by_category(self):
        r = client.get("/api/shop/products?category=滋补食材")
        assert r.status_code == 200
        products = r.json()["products"]
        assert all(p["category"] == "滋补食材" for p in products)

    def test_list_products_by_keyword(self):
        r = client.get("/api/shop/products?keyword=红枣")
        assert r.status_code == 200
        products = r.json()["products"]
        assert any("红枣" in p["name"] for p in products)

    def test_get_product_detail(self):
        r = client.get("/api/shop/products/1")
        assert r.status_code == 200
        product = r.json()
        assert product["id"] == 1
        assert product["name"]
        assert product["price"] > 0

    def test_get_product_not_found(self):
        r = client.get("/api/shop/products/99999")
        assert r.status_code == 404

    def test_list_product_categories(self):
        r = client.get("/api/shop/products/categories")
        assert r.status_code == 200
        categories = r.json()["categories"]
        assert len(categories) >= 5

    def test_list_bundles(self):
        r = client.get("/api/shop/bundles")
        assert r.status_code == 200
        bundles = r.json()["bundles"]
        assert len(bundles) >= 7

    def test_get_bundle_detail(self):
        r = client.get("/api/shop/bundles/1")
        assert r.status_code == 200
        bundle = r.json()
        assert bundle["id"] == 1
        assert bundle["name"]
        assert len(bundle["items"]) > 0

    def test_add_to_cart_product(self):
        token, user = create_test_user()
        r = client.post("/api/cart", json={"product_id": 1, "quantity": 2}, headers=auth_header(token))
        assert r.status_code == 200
        assert r.json()["product_id"] == 1
        assert r.json()["quantity"] == 2

    def test_add_to_cart_bundle(self):
        token, user = create_test_user()
        r = client.post("/api/cart", json={"bundle_id": 1, "quantity": 1}, headers=auth_header(token))
        assert r.status_code == 200
        assert r.json()["bundle_id"] == 1

    def test_add_to_cart_no_item(self):
        token, user = create_test_user()
        r = client.post("/api/cart", json={"quantity": 1}, headers=auth_header(token))
        assert r.status_code == 400

    def test_get_cart(self):
        token, user = create_test_user()
        client.post("/api/cart", json={"product_id": 1, "quantity": 2}, headers=auth_header(token))
        r = client.get("/api/cart", headers=auth_header(token))
        assert r.status_code == 200
        cart = r.json()
        assert cart["count"] >= 1
        assert cart["total"] > 0
        assert len(cart["items"]) >= 1

    def test_get_cart_empty(self):
        token, user = create_test_user()
        r = client.get("/api/cart", headers=auth_header(token))
        assert r.status_code == 200
        assert r.json()["count"] == 0

    def test_update_cart_item(self):
        token, user = create_test_user()
        add_r = client.post("/api/cart", json={"product_id": 1, "quantity": 1}, headers=auth_header(token))
        item_id = add_r.json()["id"]
        r = client.put(f"/api/cart/{item_id}", json={"quantity": 5}, headers=auth_header(token))
        assert r.status_code == 200

    def test_remove_cart_item(self):
        token, user = create_test_user()
        add_r = client.post("/api/cart", json={"product_id": 1, "quantity": 1}, headers=auth_header(token))
        item_id = add_r.json()["id"]
        r = client.delete(f"/api/cart/{item_id}", headers=auth_header(token))
        assert r.status_code == 200

    def test_clear_cart(self):
        token, user = create_test_user()
        client.post("/api/cart", json={"product_id": 1, "quantity": 1}, headers=auth_header(token))
        r = client.delete("/api/cart", headers=auth_header(token))
        assert r.status_code == 200

    def test_create_order(self):
        token, user = create_test_user()
        client.post("/api/cart", json={"product_id": 1, "quantity": 1}, headers=auth_header(token))
        r = client.post("/api/orders", json={
            "name": "测试用户", "phone": "13800138000",
            "province": "上海市", "city": "上海市",
            "district": "浦东新区", "detail": "测试地址123号",
            "remark": "测试订单"
        }, headers=auth_header(token))
        assert r.status_code == 200
        order = r.json()
        assert order["id"] > 0
        assert order["status"] == "pending"
        assert order["total_amount"] > 0

    def test_create_order_empty_cart(self):
        token, user = create_test_user()
        r = client.post("/api/orders", json={
            "name": "测试", "phone": "13800138000",
            "province": "上海", "city": "上海",
            "district": "浦东", "detail": "测试"
        }, headers=auth_header(token))
        assert r.status_code == 400

    def test_pay_order(self):
        token, user = create_test_user()
        client.post("/api/cart", json={"product_id": 1, "quantity": 1}, headers=auth_header(token))
        order_r = client.post("/api/orders", json={
            "name": "测试", "phone": "13800138000",
            "province": "上海", "city": "上海",
            "district": "浦东", "detail": "测试"
        }, headers=auth_header(token))
        order_id = order_r.json()["id"]
        r = client.post(f"/api/orders/{order_id}/pay", headers=auth_header(token))
        assert r.status_code == 200
        assert r.json()["status"] == "paid"

    def test_pay_order_already_paid(self):
        token, user = create_test_user()
        client.post("/api/cart", json={"product_id": 1, "quantity": 1}, headers=auth_header(token))
        order_r = client.post("/api/orders", json={
            "name": "测试", "phone": "13800138000",
            "province": "上海", "city": "上海",
            "district": "浦东", "detail": "测试"
        }, headers=auth_header(token))
        order_id = order_r.json()["id"]
        client.post(f"/api/orders/{order_id}/pay", headers=auth_header(token))
        r = client.post(f"/api/orders/{order_id}/pay", headers=auth_header(token))
        assert r.status_code == 400

    def test_list_orders(self):
        token, user = create_test_user()
        client.post("/api/cart", json={"product_id": 1, "quantity": 1}, headers=auth_header(token))
        client.post("/api/orders", json={
            "name": "测试", "phone": "13800138000",
            "province": "上海", "city": "上海",
            "district": "浦东", "detail": "测试"
        }, headers=auth_header(token))
        r = client.get("/api/orders", headers=auth_header(token))
        assert r.status_code == 200
        assert len(r.json()["orders"]) >= 1

    def test_get_order_detail(self):
        token, user = create_test_user()
        client.post("/api/cart", json={"product_id": 1, "quantity": 1}, headers=auth_header(token))
        order_r = client.post("/api/orders", json={
            "name": "测试", "phone": "13800138000",
            "province": "上海", "city": "上海",
            "district": "浦东", "detail": "测试"
        }, headers=auth_header(token))
        order_id = order_r.json()["id"]
        r = client.get(f"/api/orders/{order_id}", headers=auth_header(token))
        assert r.status_code == 200
        assert r.json()["id"] == order_id


# ==================== 用户中心测试 ====================

class TestUserCenter:
    def test_user_stats(self):
        token, user = create_test_user()
        r = client.get("/api/user/stats", headers=auth_header(token))
        assert r.status_code == 200
        assert "order_count" in r.json()
        assert "total_points" in r.json()

    def test_user_points_log(self):
        token, user = create_test_user()
        r = client.get("/api/user/points", headers=auth_header(token))
        assert r.status_code == 200
        assert "logs" in r.json()
        assert "total_points" in r.json()

    def test_user_downline_empty(self):
        token, user = create_test_user()
        r = client.get("/api/user/downline", headers=auth_header(token))
        assert r.status_code == 200
        assert "downline" in r.json()

    def test_list_addresses(self):
        token, user = create_test_user()
        r = client.get("/api/user/addresses", headers=auth_header(token))
        assert r.status_code == 200
        assert "addresses" in r.json()

    def test_create_address(self):
        token, user = create_test_user()
        r = client.post("/api/user/addresses", json={
            "name": "测试", "phone": "13800138000",
            "province": "上海", "city": "上海",
            "district": "浦东", "detail": "测试地址",
            "is_default": True
        }, headers=auth_header(token))
        assert r.status_code == 200

    def test_invite_qrcode(self):
        token, user = create_test_user()
        r = client.get("/api/user/invite-qrcode", headers=auth_header(token))
        assert r.status_code == 200
        assert "qrcode" in r.json()

    def test_share_qrcode(self):
        r = client.get("/api/share/qrcode?url=http://127.0.0.1:8765")
        assert r.status_code == 200
        assert "qrcode" in r.json()


# ==================== 分销积分测试 ====================

class TestReferral:
    def test_invite_creates_relation(self):
        token1, user1 = create_test_user()
        invite_code = user1["invite_code"]
        token2, user2 = create_test_user(invite_code=invite_code)
        assert user2["invited_by"] == user1["id"]

    def test_inviter_gets_signup_points(self):
        token1, user1 = create_test_user()
        invite_code = user1["invite_code"]
        create_test_user(invite_code=invite_code)
        r = client.get("/api/user/stats", headers=auth_header(token1))
        assert r.json()["total_points"] >= 100

    def test_inviter_gets_purchase_points(self):
        token1, user1 = create_test_user()
        invite_code = user1["invite_code"]
        token2, user2 = create_test_user(invite_code=invite_code)
        client.post("/api/cart", json={"product_id": 1, "quantity": 1}, headers=auth_header(token2))
        order_r = client.post("/api/orders", json={
            "name": "测试", "phone": "13800138000",
            "province": "上海", "city": "上海",
            "district": "浦东", "detail": "测试"
        }, headers=auth_header(token2))
        order_id = order_r.json()["id"]
        client.post(f"/api/orders/{order_id}/pay", headers=auth_header(token2))
        r = client.get("/api/user/stats", headers=auth_header(token1))
        assert r.json()["total_points"] > 100

    def test_downline_lists_invited_users(self):
        token1, user1 = create_test_user()
        invite_code = user1["invite_code"]
        create_test_user(invite_code=invite_code)
        r = client.get("/api/user/downline", headers=auth_header(token1))
        assert len(r.json()["downline"]) >= 1


# ==================== 推荐引擎测试 ====================

class TestRecommender:
    def test_list_regions(self):
        r = client.get("/api/regions")
        assert r.status_code == 200
        regions = r.json()["regions"]
        assert len(regions) == 8
        assert "华东" in regions
        assert "华北" in regions

    def test_get_region_detail(self):
        r = client.get("/api/regions/华东")
        assert r.status_code == 200
        data = r.json()
        assert data["name"] == "华东地区"
        assert "climate" in data
        assert "dietary_focus" in data

    def test_recommend_basic(self):
        r = client.post("/api/recommend", json={
            "region": "华东", "season": "夏季",
            "symptoms": ["失眠"], "constitution": "阴虚质"
        })
        assert r.status_code == 200
        data = r.json()
        assert data["region"] == "华东"
        assert data["season"] == "夏季"
        assert data["region_profile"]["name"] == "华东地区"
        assert "seasonal_advice" in data

    def test_recommend_has_foods(self):
        r = client.post("/api/recommend", json={
            "region": "华东", "season": "夏季",
            "symptoms": ["失眠"], "constitution": "阴虚质"
        })
        data = r.json()
        assert len(data["recommended_foods"]) > 0

    def test_recommend_has_recipes(self):
        r = client.post("/api/recommend", json={
            "region": "华东", "season": "夏季",
            "symptoms": ["失眠"], "constitution": "阴虚质"
        })
        data = r.json()
        assert len(data["recommended_recipes"]) > 0

    def test_recommend_auto_season(self):
        r = client.post("/api/recommend", json={"region": "华北"})
        assert r.status_code == 200
        assert r.json()["season"] in ["春季", "夏季", "秋季", "冬季"]

    def test_recommend_different_regions_different_foods(self):
        r1 = client.post("/api/recommend", json={"region": "华南", "season": "夏季"})
        r2 = client.post("/api/recommend", json={"region": "东北", "season": "冬季"})
        foods1 = [f["name"] for f in r1.json()["recommended_foods"]]
        foods2 = [f["name"] for f in r2.json()["recommended_foods"]]
        assert foods1 != foods2


# ==================== 管理后台测试 ====================

class TestAdmin:
    def test_admin_stats_no_auth(self):
        r = client.get("/api/admin/stats")
        assert r.status_code == 401

    def test_admin_stats_normal_user_forbidden(self):
        token, user = create_test_user()
        r = client.get("/api/admin/stats", headers=auth_header(token))
        assert r.status_code == 403

    def test_admin_content_categories(self):
        token, user = create_admin_user()
        r = client.get("/api/admin/content/categories", headers=auth_header(token))
        assert r.status_code == 200
        assert len(r.json()) >= 7

    def test_admin_content_list(self):
        token, user = create_admin_user()
        r = client.get("/api/admin/content/diseases", headers=auth_header(token))
        assert r.status_code == 200
        assert "items" in r.json()

    def test_admin_products_list(self):
        token, user = create_admin_user()
        r = client.get("/api/admin/products", headers=auth_header(token))
        assert r.status_code == 200

    def test_admin_bundles_list(self):
        token, user = create_admin_user()
        r = client.get("/api/admin/bundles", headers=auth_header(token))
        assert r.status_code == 200

    def test_admin_orders_list(self):
        token, user = create_admin_user()
        r = client.get("/api/admin/orders", headers=auth_header(token))
        assert r.status_code == 200

    def test_admin_users_list(self):
        token, user = create_admin_user()
        r = client.get("/api/admin/users", headers=auth_header(token))
        assert r.status_code == 200

    def test_admin_create_product(self):
        token, user = create_admin_user()
        r = client.post("/api/admin/products", json={
            "name": "测试商品", "category": "测试分类",
            "description": "测试描述", "price": 99.9,
            "stock": 100, "unit": "个"
        }, headers=auth_header(token))
        assert r.status_code == 200

    def test_admin_update_product(self):
        token, user = create_admin_user()
        r = client.put("/api/admin/products/1", json={
            "name": "修改后的商品名", "price": 49.9
        }, headers=auth_header(token))
        assert r.status_code == 200

    def test_admin_adjust_user_points(self):
        token_admin, admin = create_admin_user()
        token_user, normal_user = create_test_user()
        r = client.post(f"/api/admin/users/{normal_user['id']}/points", json={
            "points": 50, "description": "测试调整"
        }, headers=auth_header(token_admin))
        assert r.status_code == 200


# ==================== 健康知识API测试（回归） ====================

class TestHealthAPI:
    def test_health_check(self):
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"
        assert r.json()["version"].startswith("2.")

    def test_diseases_list(self):
        r = client.get("/api/diseases")
        assert r.status_code == 200
        assert len(r.json()["diseases"]) >= 16

    def test_disease_detail(self):
        r = client.get("/api/diseases/hypertension")
        assert r.status_code == 200

    def test_symptom_check(self):
        r = client.post("/api/symptom-check", json={"symptoms": ["失眠", "头晕"]})
        assert r.status_code == 200
        assert "matched_conditions" in r.json()

    def test_dietary_list(self):
        r = client.get("/api/dietary-therapy")
        assert r.status_code == 200
        assert len(r.json()["recipes"]) >= 12

    def test_foods_list(self):
        r = client.get("/api/foods")
        assert r.status_code == 200

    def test_constitution_questions(self):
        r = client.get("/api/constitution/questions")
        assert r.status_code == 200
        assert len(r.json()["questions"]) > 0

    def test_seasonal(self):
        r = client.get("/api/seasonal")
        assert r.status_code == 200

    def test_prevention(self):
        r = client.get("/api/prevention")
        assert r.status_code == 200

    def test_search(self):
        r = client.get("/api/search?q=枸杞")
        assert r.status_code == 200
        assert "results" in r.json()

    def test_daily_tip(self):
        r = client.get("/api/daily-tip")
        assert r.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
