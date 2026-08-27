#!/usr/bin/env python3
"""电商模块 - 商品、购物车、订单、积分分销"""

import secrets
from datetime import datetime
from typing import List, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from .models import (
    User, Product, ProductBundle, CartItem, Order,
    PointsLog, ReferralRelation, Address, Message,
)

REFERRAL_POINTS_RATE = 0.05  # 下级购买，上级获得订单金额5%的积分（1元=1积分）


def generate_order_no() -> str:
    """生成订单号"""
    return "HA" + datetime.now().strftime("%Y%m%d%H%M%S") + secrets.token_hex(3).upper()


# ==================== 商品 ====================

def list_products(db: Session, category: Optional[str] = None, keyword: Optional[str] = None) -> List[dict]:
    """获取商品列表"""
    query = db.query(Product).filter(Product.is_active == True)
    if category:
        query = query.filter(Product.category == category)
    if keyword:
        query = query.filter(Product.name.contains(keyword))
    products = query.order_by(Product.sales.desc()).all()
    return [p.to_dict() for p in products]


def get_product(db: Session, product_id: int) -> Optional[dict]:
    """获取商品详情（含相关套装）"""
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return None
    result = product.to_dict()
    # 查找包含该商品的套装
    bundles = db.query(ProductBundle).filter(ProductBundle.is_active == True).all()
    related_bundles = []
    for b in bundles:
        items = b.items
        if any(item.get("product_id") == product_id for item in items):
            related_bundles.append(b.to_dict())
    result["related_bundles"] = related_bundles
    return result


def list_bundles(db: Session, recipe_id: Optional[str] = None) -> List[dict]:
    """获取商品套装列表"""
    query = db.query(ProductBundle).filter(ProductBundle.is_active == True)
    if recipe_id:
        query = query.filter(ProductBundle.related_recipe_id == recipe_id)
    bundles = query.order_by(ProductBundle.sales.desc()).all()
    return [b.to_dict() for b in bundles]


def get_bundle(db: Session, bundle_id: int) -> Optional[dict]:
    """获取套装详情"""
    bundle = db.query(ProductBundle).filter(ProductBundle.id == bundle_id).first()
    if not bundle:
        return None
    return bundle.to_dict()


def get_product_categories(db: Session) -> List[str]:
    """获取商品分类列表"""
    products = db.query(Product.category).distinct().all()
    return [p[0] for p in products if p[0]]


# ==================== 购物车 ====================

def get_cart(db: Session, user_id: int) -> List[dict]:
    """获取购物车列表（含商品详情）"""
    items = db.query(CartItem).filter(CartItem.user_id == user_id).all()
    result = []
    for item in items:
        item_dict = item.to_dict()
        if item.is_bundle and item.bundle_id:
            bundle = db.query(ProductBundle).filter(ProductBundle.id == item.bundle_id).first()
            if bundle:
                item_dict["name"] = bundle.name
                item_dict["price"] = bundle.price
                item_dict["image"] = bundle.image
                item_dict["type"] = "套装"
        elif item.product_id:
            product = db.query(Product).filter(Product.id == item.product_id).first()
            if product:
                item_dict["name"] = product.name
                item_dict["price"] = product.price
                item_dict["image"] = product.image
                item_dict["type"] = "单品"
        item_dict["subtotal"] = round(item_dict.get("price", 0) * item.quantity, 2)
        result.append(item_dict)
    return result


def add_to_cart(db: Session, user_id: int, product_id: Optional[int] = None,
                 bundle_id: Optional[int] = None, quantity: int = 1) -> dict:
    """添加到购物车"""
    is_bundle = bundle_id is not None

    # 检查是否已存在
    existing = db.query(CartItem).filter(
        CartItem.user_id == user_id,
        CartItem.product_id == product_id,
        CartItem.bundle_id == bundle_id,
        CartItem.is_bundle == is_bundle,
    ).first()

    if existing:
        existing.quantity += quantity
        db.commit()
        db.refresh(existing)
        return existing.to_dict()

    item = CartItem(
        user_id=user_id,
        product_id=product_id,
        bundle_id=bundle_id,
        is_bundle=is_bundle,
        quantity=quantity,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item.to_dict()


def update_cart_item(db: Session, user_id: int, cart_item_id: int, quantity: int) -> dict:
    """更新购物车商品数量"""
    item = db.query(CartItem).filter(
        CartItem.id == cart_item_id,
        CartItem.user_id == user_id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="购物车商品不存在")
    if quantity <= 0:
        db.delete(item)
        db.commit()
        return {"message": "已移除"}
    item.quantity = quantity
    db.commit()
    db.refresh(item)
    return item.to_dict()


def remove_cart_item(db: Session, user_id: int, cart_item_id: int) -> dict:
    """移除购物车商品"""
    item = db.query(CartItem).filter(
        CartItem.id == cart_item_id,
        CartItem.user_id == user_id,
    ).first()
    if not item:
        raise HTTPException(status_code=404, detail="购物车商品不存在")
    db.delete(item)
    db.commit()
    return {"message": "已移除"}


def clear_cart(db: Session, user_id: int) -> dict:
    """清空购物车"""
    db.query(CartItem).filter(CartItem.user_id == user_id).delete()
    db.commit()
    return {"message": "购物车已清空"}


# ==================== 订单 ====================

def create_order(db: Session, user_id: int, address_data: dict, remark: str = "") -> dict:
    """创建订单（从购物车结算）"""
    cart_items = get_cart(db, user_id)
    if not cart_items:
        raise HTTPException(status_code=400, detail="购物车为空")

    total_amount = sum(item.get("subtotal", 0) for item in cart_items)
    order_no = generate_order_no()

    order = Order(
        order_no=order_no,
        user_id=user_id,
        total_amount=round(total_amount, 2),
        status="pending",
        shipping_name=address_data.get("name", ""),
        shipping_phone=address_data.get("phone", ""),
        shipping_address=address_data.get("full_address", address_data.get("detail", "")),
        items=cart_items,
        remark=remark,
    )
    db.add(order)
    db.flush()

    # 首次购物：自动保存收货信息到用户Profile和地址簿
    user = db.query(User).filter(User.id == user_id).first()
    if user and not user.default_shipping_name:
        user.default_shipping_name = address_data.get("name", "")
        user.default_shipping_phone = address_data.get("phone", "")
        user.default_shipping_address = address_data.get("full_address", address_data.get("detail", ""))
    # 保存到地址簿（如果用户尚无地址）
    existing_addr = db.query(Address).filter(Address.user_id == user_id).first()
    if not existing_addr:
        addr = Address(
            user_id=user_id,
            name=address_data.get("name", ""),
            phone=address_data.get("phone", ""),
            province=address_data.get("province", ""),
            city=address_data.get("city", ""),
            district=address_data.get("district", ""),
            detail=address_data.get("detail", ""),
            is_default=True,
        )
        db.add(addr)

    # 清空购物车
    db.query(CartItem).filter(CartItem.user_id == user_id).delete()

    db.commit()
    db.refresh(order)
    return order.to_dict()


def pay_order(db: Session, user_id: int, order_id: int) -> dict:
    """模拟支付订单（触发积分分销）"""
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id,
    ).first()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")
    if order.status != "pending":
        raise HTTPException(status_code=400, detail="订单状态异常")

    order.status = "paid"
    order.paid_at = datetime.now()

    # 更新商品销量
    for item in order.items:
        if item.get("is_bundle") and item.get("bundle_id"):
            bundle = db.query(ProductBundle).filter(ProductBundle.id == item["bundle_id"]).first()
            if bundle:
                bundle.sales += item.get("quantity", 1)
        elif item.get("product_id"):
            product = db.query(Product).filter(Product.id == item["product_id"]).first()
            if product:
                product.sales += item.get("quantity", 1)

    # 分销返积分
    _distribute_points(db, user_id, order.id, order.total_amount)

    # 发送支付成功消息
    _create_message(db, user_id, "order", "订单支付成功",
                    f"您的订单 {order.order_no} 已支付成功，金额 ¥{order.total_amount}，我们将尽快为您发货。",
                    order.id)

    db.commit()
    db.refresh(order)
    return order.to_dict()


def _distribute_points(db: Session, buyer_id: int, order_id: int, amount: float):
    """分销返积分：上级获得订单金额5%的积分"""
    relation = db.query(ReferralRelation).filter(
        ReferralRelation.child_id == buyer_id,
        ReferralRelation.level == 1,
    ).first()
    if not relation:
        return

    parent = db.query(User).filter(User.id == relation.parent_id).first()
    if not parent:
        return

    points = int(amount * REFERRAL_POINTS_RATE)
    if points <= 0:
        return

    parent.total_points += points
    log = PointsLog(
        user_id=parent.id,
        points=points,
        type="earn",
        source="referral_purchase",
        related_order_id=order_id,
        description=f"下级购买订单奖励 {points} 积分",
    )
    db.add(log)


def list_orders(db: Session, user_id: int, status: Optional[str] = None) -> List[dict]:
    """获取用户订单列表"""
    query = db.query(Order).filter(Order.user_id == user_id)
    if status:
        query = query.filter(Order.status == status)
    orders = query.order_by(Order.created_at.desc()).all()
    return [o.to_dict() for o in orders]


def get_order(db: Session, user_id: int, order_id: int) -> Optional[dict]:
    """获取订单详情"""
    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user_id,
    ).first()
    if not order:
        return None
    return order.to_dict()


# ==================== 地址 ====================

def list_addresses(db: Session, user_id: int) -> List[dict]:
    """获取收货地址列表"""
    addresses = db.query(Address).filter(Address.user_id == user_id).order_by(Address.is_default.desc()).all()
    return [a.to_dict() for a in addresses]


def create_address(db: Session, user_id: int, data: dict) -> dict:
    """创建收货地址"""
    if data.get("is_default"):
        db.query(Address).filter(Address.user_id == user_id).update({"is_default": False})
    addr = Address(
        user_id=user_id,
        name=data.get("name", ""),
        phone=data.get("phone", ""),
        province=data.get("province", ""),
        city=data.get("city", ""),
        district=data.get("district", ""),
        detail=data.get("detail", ""),
        is_default=data.get("is_default", False),
    )
    db.add(addr)
    db.commit()
    db.refresh(addr)
    return addr.to_dict()


# ==================== 积分 ====================

def get_points_log(db: Session, user_id: int, limit: int = 50) -> List[dict]:
    """获取积分流水"""
    logs = db.query(PointsLog).filter(PointsLog.user_id == user_id).order_by(
        PointsLog.created_at.desc()
    ).limit(limit).all()
    return [l.to_dict() for l in logs]


def get_user_stats(db: Session, user_id: int) -> dict:
    """获取用户统计信息"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    downline = db.query(ReferralRelation).filter(
        ReferralRelation.parent_id == user_id
    ).count()
    orders = db.query(Order).filter(Order.user_id == user_id).count()
    total_spent = db.query(Order).filter(
        Order.user_id == user_id,
        Order.status.in_(["paid", "shipped", "completed"]),
    ).all()
    total_amount = sum(o.total_amount for o in total_spent)

    return {
        "user": user.to_dict(),
        "total_points": user.total_points,
        "downline_count": downline,
        "order_count": orders,
        "total_spent": round(total_amount, 2),
    }


# ==================== 消息通知 ====================

def _create_message(db: Session, user_id: int, msg_type: str, title: str,
                    content: str, related_order_id: Optional[int] = None):
    """创建消息通知（内部函数）"""
    msg = Message(
        user_id=user_id,
        type=msg_type,
        title=title,
        content=content,
        related_order_id=related_order_id,
    )
    db.add(msg)


def get_user_messages(db: Session, user_id: int, limit: int = 50) -> List[dict]:
    """获取用户消息列表"""
    messages = db.query(Message).filter(
        Message.user_id == user_id
    ).order_by(Message.created_at.desc()).limit(limit).all()
    return [m.to_dict() for m in messages]


def get_unread_count(db: Session, user_id: int) -> int:
    """获取未读消息数"""
    return db.query(Message).filter(
        Message.user_id == user_id,
        Message.is_read == False,
    ).count()


def mark_message_read(db: Session, user_id: int, message_id: int) -> dict:
    """标记消息为已读"""
    msg = db.query(Message).filter(
        Message.id == message_id,
        Message.user_id == user_id,
    ).first()
    if not msg:
        raise HTTPException(status_code=404, detail="消息不存在")
    msg.is_read = True
    db.commit()
    return {"message": "已读"}


def mark_all_read(db: Session, user_id: int) -> dict:
    """全部标记为已读"""
    db.query(Message).filter(
        Message.user_id == user_id,
        Message.is_read == False,
    ).update({"is_read": True})
    db.commit()
    return {"message": "全部已读"}


def broadcast_message(db: Session, msg_type: str, title: str, content: str) -> dict:
    """管理员广播消息给所有用户"""
    users = db.query(User).all()
    count = 0
    for user in users:
        _create_message(db, user.id, msg_type, title, content)
        count += 1
    db.commit()
    return {"sent": count, "message": "广播成功"}


# ==================== 订单物流管理（管理员） ====================

def update_order_shipping(db: Session, order_id: int, tracking_number: str = "",
                          shipping_company: str = "", admin_note: str = "",
                          status: Optional[str] = None) -> dict:
    """管理员更新订单物流信息"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")

    if tracking_number:
        order.tracking_number = tracking_number
    if shipping_company:
        order.shipping_company = shipping_company
    if admin_note:
        order.admin_note = admin_note

    # 状态变更时发送消息
    if status and status != order.status:
        old_status = order.status
        order.status = status
        if status == "shipped":
            order.shipped_at = datetime.now()
            _create_message(db, order.user_id, "order", "订单已发货",
                            f"您的订单 {order.order_no} 已发货，物流公司：{shipping_company or '待填写'}，运单号：{tracking_number or '待填写'}",
                            order.id)
        elif status == "completed":
            order.completed_at = datetime.now()
            _create_message(db, order.user_id, "order", "订单已完成",
                            f"您的订单 {order.order_no} 已完成，感谢您的购买！",
                            order.id)
        elif status == "cancelled":
            _create_message(db, order.user_id, "order", "订单已取消",
                            f"您的订单 {order.order_no} 已取消。",
                            order.id)

    db.commit()
    db.refresh(order)
    return order.to_dict()


def admin_send_order_message(db: Session, order_id: int, title: str, content: str) -> dict:
    """管理员针对订单给用户发消息"""
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="订单不存在")
    _create_message(db, order.user_id, "order", title, content, order.id)
    db.commit()
    return {"message": "发送成功"}
