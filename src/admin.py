#!/usr/bin/env python3
"""管理员模块 - 内容/商品/订单/用户的增删改查

管理员可以对所有语料库内容（JSON文件）进行增删改查，
以及管理商品、订单、用户等数据库内容。
"""

import json
import os
from typing import Any, Dict, List, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from .corpus_loader import CORPUS_FILES
from .database import BASE_DIR
from .models import User, Product, ProductBundle, Order, PointsLog, ReferralRelation

CORPUS_DIR = os.path.join(BASE_DIR, "corpus")


# ==================== 内容管理（JSON语料库） ====================

def list_content_categories() -> List[Dict[str, Any]]:
    """获取所有内容分类及统计"""
    result = []
    for category, filename in CORPUS_FILES.items():
        filepath = os.path.join(CORPUS_DIR, filename)
        count = 0
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                count = len(data) if isinstance(data, list) else 1
        result.append({
            "category": category,
            "filename": filename,
            "count": count,
        })
    return result


def get_content_list(category: str) -> List[Dict[str, Any]]:
    """获取指定分类的内容列表"""
    if category not in CORPUS_FILES:
        raise HTTPException(status_code=404, detail=f"分类 {category} 不存在")
    filepath = os.path.join(CORPUS_DIR, CORPUS_FILES[category])
    if not os.path.exists(filepath):
        return []
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def get_content_item(category: str, item_id: str) -> Optional[Dict[str, Any]]:
    """获取指定内容详情"""
    items = get_content_list(category)
    for item in items:
        if item.get("id") == item_id:
            return item
    return None


def create_content_item(category: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """创建内容条目"""
    if category not in CORPUS_FILES:
        raise HTTPException(status_code=404, detail=f"分类 {category} 不存在")
    items = get_content_list(category)

    # 自动生成ID
    if "id" not in data or not data["id"]:
        import secrets
        data["id"] = f"{category[:3]}_{secrets.token_hex(4)}"

    # 检查ID重复
    for item in items:
        if item.get("id") == data["id"]:
            raise HTTPException(status_code=400, detail=f"ID {data['id']} 已存在")

    items.append(data)
    _save_content(category, items)
    return data


def update_content_item(category: str, item_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """更新内容条目"""
    items = get_content_list(category)
    found = False
    for i, item in enumerate(items):
        if item.get("id") == item_id:
            data["id"] = item_id  # 保持ID不变
            items[i] = data
            found = True
            break
    if not found:
        raise HTTPException(status_code=404, detail=f"ID {item_id} 不存在")
    _save_content(category, items)
    return data


def delete_content_item(category: str, item_id: str) -> Dict[str, str]:
    """删除内容条目"""
    items = get_content_list(category)
    original_len = len(items)
    items = [item for item in items if item.get("id") != item_id]
    if len(items) == original_len:
        raise HTTPException(status_code=404, detail=f"ID {item_id} 不存在")
    _save_content(category, items)
    return {"message": "删除成功"}


def _save_content(category: str, items: List[Dict[str, Any]]):
    """保存内容到JSON文件"""
    filepath = os.path.join(CORPUS_DIR, CORPUS_FILES[category])
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


# ==================== 商品管理 ====================

def admin_list_products(db: Session) -> List[dict]:
    """管理员获取所有商品（含下架）"""
    products = db.query(Product).order_by(Product.id.desc()).all()
    return [p.to_dict() for p in products]


def admin_create_product(db: Session, data: dict) -> dict:
    """创建商品"""
    product = Product(**{k: v for k, v in data.items() if k in Product.__table__.columns.keys()})
    db.add(product)
    db.commit()
    db.refresh(product)
    return product.to_dict()


def admin_update_product(db: Session, product_id: int, data: dict) -> dict:
    """更新商品"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="商品不存在")
    for key, value in data.items():
        if hasattr(product, key):
            setattr(product, key, value)
    db.commit()
    db.refresh(product)
    return product.to_dict()


def admin_delete_product(db: Session, product_id: int) -> dict:
    """删除商品（软删除：下架）"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="商品不存在")
    product.is_active = False
    db.commit()
    return {"message": "商品已下架"}


# ==================== 套装管理 ====================

def admin_list_bundles(db: Session) -> List[dict]:
    """获取所有套装"""
    bundles = db.query(ProductBundle).order_by(ProductBundle.id.desc()).all()
    return [b.to_dict() for b in bundles]


def admin_create_bundle(db: Session, data: dict) -> dict:
    """创建套装"""
    items = data.pop("items", [])
    bundle = ProductBundle(**{k: v for k, v in data.items() if k in ProductBundle.__table__.columns.keys()})
    bundle.items = items
    db.add(bundle)
    db.commit()
    db.refresh(bundle)
    return bundle.to_dict()


def admin_update_bundle(db: Session, bundle_id: int, data: dict) -> dict:
    """更新套装"""
    bundle = db.query(ProductBundle).filter(ProductBundle.id == bundle_id).first()
    if not bundle:
        raise HTTPException(status_code=404, detail="套装不存在")
    items = data.pop("items", None)
    for key, value in data.items():
        if hasattr(bundle, key):
            setattr(bundle, key, value)
    if items is not None:
        bundle.items = items
    db.commit()
    db.refresh(bundle)
    return bundle.to_dict()


def admin_delete_bundle(db: Session, bundle_id: int) -> dict:
    """删除套装"""
    bundle = db.query(ProductBundle).filter(ProductBundle.id == bundle_id).first()
    if not bundle:
        raise HTTPException(status_code=404, detail="套装不存在")
    bundle.is_active = False
    db.commit()
    return {"message": "套装已下架"}


# ==================== 订单管理 ====================

def admin_list_orders(db: Session, status: Optional[str] = None) -> List[dict]:
    """获取所有订单"""
    query = db.query(Order)
    if status:
        query = query.filter(Order.status == status)
    orders = query.order_by(Order.created_at.desc()).all()
    return [o.to_dict() for o in orders]


def admin_update_order_status(db: Session, order_id: int, status: str) -> dict:
    """更新订单状态"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")
    valid_statuses = ["pending", "paid", "shipped", "completed", "cancelled"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"无效状态: {status}")
    order.status = status
    db.commit()
    db.refresh(order)
    return order.to_dict()


# ==================== 用户管理 ====================

def admin_list_users(db: Session, keyword: Optional[str] = None) -> List[dict]:
    """获取所有用户"""
    query = db.query(User)
    if keyword:
        query = query.filter(User.nickname.contains(keyword))
    users = query.order_by(User.id.desc()).all()
    return [u.to_dict() for u in users]


def admin_get_user_detail(db: Session, user_id: int) -> dict:
    """获取用户详情（含订单、积分、下级）"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    orders = db.query(Order).filter(Order.user_id == user_id).order_by(Order.created_at.desc()).limit(10).all()
    points_logs = db.query(PointsLog).filter(PointsLog.user_id == user_id).order_by(PointsLog.created_at.desc()).limit(20).all()
    downline = db.query(ReferralRelation).filter(ReferralRelation.parent_id == user_id).all()
    downline_users = []
    for r in downline:
        child = db.query(User).filter(User.id == r.child_id).first()
        if child:
            downline_users.append(child.to_dict())

    return {
        "user": user.to_dict(),
        "orders": [o.to_dict() for o in orders],
        "points_logs": [l.to_dict() for l in points_logs],
        "downline": downline_users,
    }


def admin_adjust_points(db: Session, user_id: int, points: int, description: str) -> dict:
    """管理员调整用户积分"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    user.total_points += points
    log = PointsLog(
        user_id=user_id,
        points=points,
        type="earn" if points > 0 else "spend",
        source="admin",
        description=description,
    )
    db.add(log)
    db.commit()
    db.refresh(user)
    return user.to_dict()


def admin_set_admin(db: Session, user_id: int, is_admin: bool) -> dict:
    """设置/取消管理员"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")
    user.is_admin = is_admin
    db.commit()
    db.refresh(user)
    return user.to_dict()


# ==================== 系统统计 ====================

def admin_get_stats(db: Session) -> dict:
    """获取系统统计"""
    return {
        "total_users": db.query(User).count(),
        "total_products": db.query(Product).filter(Product.is_active == True).count(),
        "total_bundles": db.query(ProductBundle).filter(ProductBundle.is_active == True).count(),
        "total_orders": db.query(Order).count(),
        "paid_orders": db.query(Order).filter(Order.status == "paid").count(),
        "total_revenue": round(sum(o.total_amount for o in db.query(Order).filter(Order.status.in_(["paid", "shipped", "completed"])).all()), 2),
        "total_referral_relations": db.query(ReferralRelation).count(),
        "total_points_distributed": db.query(PointsLog).filter(PointsLog.type == "earn").all(),
    }
