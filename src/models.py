#!/usr/bin/env python3
"""数据库模型 - 用户、商品、订单、购物车、积分、分销关系"""

import json
import secrets
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime,
    Text, ForeignKey, UniqueConstraint, Index,
)
from sqlalchemy.orm import relationship

from .database import Base


def generate_invite_code():
    """生成6位邀请码"""
    return secrets.token_hex(3).upper()


class User(Base):
    """用户表"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    openid = Column(String(64), unique=True, index=True, nullable=False)
    nickname = Column(String(64), default="健康达人")
    avatar = Column(String(256), default="")
    phone = Column(String(20), default="")
    invite_code = Column(String(16), unique=True, index=True, default=generate_invite_code)
    invited_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    total_points = Column(Integer, default=0)
    is_admin = Column(Boolean, default=False)
    # ===== 个人Profile =====
    birthday = Column(String(10), default="")  # YYYY-MM-DD
    gender = Column(String(8), default="")  # male/female
    region = Column(String(16), default="")  # 华北/东北/华东/华中/华南/西南/西北/港澳台
    constitution_type = Column(String(16), default="")  # 平和质/气虚质/...
    profile_completed = Column(Boolean, default=False)
    # ===== 微信信息 =====
    wechat_nickname = Column(String(64), default="")
    wechat_avatar = Column(String(256), default="")
    # ===== 默认收货信息（首次购物后自动保存） =====
    default_shipping_name = Column(String(64), default="")
    default_shipping_phone = Column(String(20), default="")
    default_shipping_address = Column(String(256), default="")
    created_at = Column(DateTime, default=datetime.now)

    inviter = relationship("User", remote_side=[id], backref="invitees")

    @property
    def age(self):
        """根据生日计算年龄"""
        if not self.birthday:
            return None
        try:
            from datetime import date
            birth = date.fromisoformat(self.birthday)
            today = date.today()
            return today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))
        except (ValueError, TypeError):
            return None

    def to_dict(self):
        return {
            "id": self.id,
            "openid": self.openid,
            "nickname": self.nickname,
            "avatar": self.avatar,
            "phone": self.phone,
            "invite_code": self.invite_code,
            "invited_by": self.invited_by,
            "total_points": self.total_points,
            "is_admin": self.is_admin,
            "birthday": self.birthday,
            "gender": self.gender,
            "region": self.region,
            "constitution_type": self.constitution_type,
            "profile_completed": self.profile_completed,
            "age": self.age,
            "wechat_nickname": self.wechat_nickname,
            "wechat_avatar": self.wechat_avatar,
            "default_shipping_name": self.default_shipping_name,
            "default_shipping_phone": self.default_shipping_phone,
            "default_shipping_address": self.default_shipping_address,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Product(Base):
    """商品表"""
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), nullable=False, index=True)
    category = Column(String(64), index=True, default="食材")
    description = Column(Text, default="")
    price = Column(Float, nullable=False, default=0)
    original_price = Column(Float, default=0)
    unit = Column(String(32), default="份")
    image = Column(String(256), default="")
    stock = Column(Integer, default=999)
    sales = Column(Integer, default=0)
    related_food_id = Column(String(64), default="", index=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "description": self.description,
            "price": self.price,
            "original_price": self.original_price,
            "unit": self.unit,
            "image": self.image,
            "stock": self.stock,
            "sales": self.sales,
            "related_food_id": self.related_food_id,
            "is_active": self.is_active,
        }


class ProductBundle(Base):
    """商品套装表（按食谱购买的汤包套装）"""
    __tablename__ = "product_bundles"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), nullable=False)
    description = Column(Text, default="")
    price = Column(Float, nullable=False, default=0)
    original_price = Column(Float, default=0)
    image = Column(String(256), default="")
    stock = Column(Integer, default=999)
    sales = Column(Integer, default=0)
    items_json = Column(Text, default="[]")  # [{"product_id":1, "quantity":1, "name":"红枣"}]
    related_recipe_id = Column(String(64), default="")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)

    @property
    def items(self):
        try:
            return json.loads(self.items_json)
        except (json.JSONDecodeError, TypeError):
            return []

    @items.setter
    def items(self, value):
        self.items_json = json.dumps(value, ensure_ascii=False)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "price": self.price,
            "original_price": self.original_price,
            "image": self.image,
            "stock": self.stock,
            "sales": self.sales,
            "items": self.items,
            "related_recipe_id": self.related_recipe_id,
            "is_active": self.is_active,
        }


class CartItem(Base):
    """购物车表"""
    __tablename__ = "cart_items"
    __table_args__ = (
        UniqueConstraint("user_id", "product_id", "is_bundle", "bundle_id", name="uq_cart_item"),
    )

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    bundle_id = Column(Integer, ForeignKey("product_bundles.id"), nullable=True)
    is_bundle = Column(Boolean, default=False)
    quantity = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "product_id": self.product_id,
            "bundle_id": self.bundle_id,
            "is_bundle": self.is_bundle,
            "quantity": self.quantity,
        }


class Order(Base):
    """订单表"""
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_no = Column(String(32), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    total_amount = Column(Float, nullable=False, default=0)
    status = Column(String(32), default="pending")  # pending/paid/shipped/completed/cancelled
    shipping_name = Column(String(64), default="")
    shipping_phone = Column(String(20), default="")
    shipping_address = Column(String(256), default="")
    items_json = Column(Text, default="[]")
    remark = Column(String(256), default="")
    # ===== 物流信息 =====
    tracking_number = Column(String(64), default="")
    shipping_company = Column(String(64), default="")
    admin_note = Column(String(512), default="")
    created_at = Column(DateTime, default=datetime.now)
    paid_at = Column(DateTime, nullable=True)
    shipped_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    @property
    def items(self):
        try:
            return json.loads(self.items_json)
        except (json.JSONDecodeError, TypeError):
            return []

    @items.setter
    def items(self, value):
        self.items_json = json.dumps(value, ensure_ascii=False)

    def to_dict(self):
        return {
            "id": self.id,
            "order_no": self.order_no,
            "user_id": self.user_id,
            "total_amount": self.total_amount,
            "status": self.status,
            "shipping_name": self.shipping_name,
            "shipping_phone": self.shipping_phone,
            "shipping_address": self.shipping_address,
            "items": self.items,
            "remark": self.remark,
            "tracking_number": self.tracking_number,
            "shipping_company": self.shipping_company,
            "admin_note": self.admin_note,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "paid_at": self.paid_at.isoformat() if self.paid_at else None,
            "shipped_at": self.shipped_at.isoformat() if self.shipped_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


class PointsLog(Base):
    """积分流水表"""
    __tablename__ = "points_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    points = Column(Integer, nullable=False)
    type = Column(String(32), default="earn")  # earn/spend
    source = Column(String(64), default="")  # referral_purchase/order/signup/admin
    related_order_id = Column(Integer, nullable=True)
    description = Column(String(256), default="")
    created_at = Column(DateTime, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "points": self.points,
            "type": self.type,
            "source": self.source,
            "related_order_id": self.related_order_id,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ReferralRelation(Base):
    """分销关系表（永久保持）"""
    __tablename__ = "referral_relations"
    __table_args__ = (
        UniqueConstraint("parent_id", "child_id", name="uq_referral"),
    )

    id = Column(Integer, primary_key=True, index=True)
    parent_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    child_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    level = Column(Integer, default=1)  # 1=直接推荐
    created_at = Column(DateTime, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "parent_id": self.parent_id,
            "child_id": self.child_id,
            "level": self.level,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Address(Base):
    """收货地址表"""
    __tablename__ = "addresses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(64), nullable=False)
    phone = Column(String(20), nullable=False)
    province = Column(String(64), default="")
    city = Column(String(64), default="")
    district = Column(String(64), default="")
    detail = Column(String(256), default="")
    is_default = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "phone": self.phone,
            "province": self.province,
            "city": self.city,
            "district": self.district,
            "detail": self.detail,
            "is_default": self.is_default,
            "full_address": f"{self.province}{self.city}{self.district}{self.detail}",
        }


class Message(Base):
    """消息通知表（优惠信息/订单状态/系统通知）"""
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    type = Column(String(32), default="system")  # promotion/order/system
    title = Column(String(128), nullable=False)
    content = Column(Text, default="")
    related_order_id = Column(Integer, nullable=True)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "type": self.type,
            "title": self.title,
            "content": self.content,
            "related_order_id": self.related_order_id,
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
