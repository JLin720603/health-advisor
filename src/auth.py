#!/usr/bin/env python3
"""认证模块 - 模拟微信一键登录 + JWT鉴权

本机运行环境下模拟微信扫码登录流程：
1. 生成登录二维码（含邀请码参数）
2. 模拟扫码确认，创建/登录用户
3. 颁发JWT令牌
真实部署时可替换为微信OAuth2.0接口
"""

import os
import io
import time
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Tuple

import jwt
import qrcode
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from .database import get_db
from .models import User, ReferralRelation

SECRET_KEY = os.environ.get("HEALTH_APP_SECRET", "health-advisor-local-secret-key-2026")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_DAYS = 30

security = HTTPBearer(auto_error=False)

# 内存存储登录会话（二维码ticket -> 邀请码/状态）
_login_sessions: dict = {}


def create_access_token(user_id: int) -> str:
    """创建JWT访问令牌"""
    expire = datetime.utcnow() + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> Optional[int]:
    """解码JWT令牌，返回用户ID"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return int(payload.get("sub"))
    except (jwt.PyJWTError, ValueError, TypeError):
        return None


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    """获取当前登录用户（依赖注入）"""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未登录，请先登录",
        )
    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="登录已过期，请重新登录",
        )
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在",
        )
    return user


def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """获取当前登录用户（可选，未登录返回None）"""
    if credentials is None:
        return None
    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        return None
    return db.query(User).filter(User.id == user_id).first()


def generate_openid() -> str:
    """生成模拟微信openid"""
    return "o" + hashlib.md5(secrets.token_bytes(16)).hexdigest()[:27]


def generate_avatar(seed: str) -> str:
    """生成模拟头像URL（使用ui-avatars）"""
    return f"https://ui-avatars.com/api/?name={seed}&background=2d8659&color=fff&size=128"


def create_login_qrcode(invite_code: Optional[str] = None) -> Tuple[str, str]:
    """生成登录二维码

    Returns:
        (ticket, qrcode_data_url)
    """
    ticket = secrets.token_hex(16)
    login_url = f"http://127.0.0.1:8765/#/wechat-login?ticket={ticket}"
    if invite_code:
        login_url += f"&invite={invite_code}"

    _login_sessions[ticket] = {
        "invite_code": invite_code,
        "status": "pending",
        "created_at": time.time(),
        "user_id": None,
    }

    # 清理过期会话（超过5分钟）
    expired = [k for k, v in _login_sessions.items() if time.time() - v["created_at"] > 300]
    for k in expired:
        del _login_sessions[k]

    # 生成二维码
    qr = qrcode.QRCode(version=1, box_size=8, border=2)
    qr.add_data(login_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#2d8659", back_color="white")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    import base64
    qrcode_data = base64.b64encode(buf.getvalue()).decode("utf-8")
    qrcode_url = f"data:image/png;base64,{qrcode_data}"

    return ticket, qrcode_url


def check_login_status(ticket: str) -> dict:
    """检查登录状态（轮询用）"""
    session = _login_sessions.get(ticket)
    if not session:
        return {"status": "expired"}
    if session["status"] == "confirmed" and session["user_id"]:
        return {
            "status": "confirmed",
            "user_id": session["user_id"],
        }
    return {"status": session["status"]}


def simulate_wechat_scan(ticket: str, db: Session) -> dict:
    """模拟微信扫码确认登录

    本机环境下模拟微信扫码授权流程，
    创建新用户或登录已有用户。
    """
    session = _login_sessions.get(ticket)
    if not session:
        raise HTTPException(status_code=400, detail="登录会话不存在或已过期")
    if session["status"] != "pending":
        raise HTTPException(status_code=400, detail="登录状态异常")

    invite_code = session.get("invite_code")

    # 管理员登录：邀请码为ADMIN01时，登录已有管理员账号
    if invite_code == "ADMIN01":
        admin = db.query(User).filter(User.invite_code == "ADMIN01", User.is_admin == True).first()
        if admin:
            session["status"] = "confirmed"
            session["user_id"] = admin.id
            token = create_access_token(admin.id)
            return {"token": token, "user": admin.to_dict()}

    # 模拟微信用户信息
    nickname = f"健康达人_{secrets.token_hex(2)}"
    openid = generate_openid()
    avatar = generate_avatar(nickname)

    # 创建用户
    user = User(
        openid=openid,
        nickname=nickname,
        avatar=avatar,
        wechat_nickname=nickname,  # 微信昵称同步到Profile
        wechat_avatar=avatar,      # 微信头像同步到Profile
    )

    # 处理邀请关系
    inviter = None
    if invite_code:
        inviter = db.query(User).filter(User.invite_code == invite_code).first()
        if inviter:
            user.invited_by = inviter.id

    db.add(user)
    db.flush()

    # 建立分销关系
    if inviter:
        relation = ReferralRelation(
            parent_id=inviter.id,
            child_id=user.id,
            level=1,
        )
        db.add(relation)

        # 新用户注册奖励邀请人积分
        inviter.total_points += 100
        from .models import PointsLog
        log = PointsLog(
            user_id=inviter.id,
            points=100,
            type="earn",
            source="signup",
            description=f"邀请新用户 {nickname} 注册奖励",
        )
        db.add(log)

    db.commit()
    db.refresh(user)

    # 更新会话状态
    session["status"] = "confirmed"
    session["user_id"] = user.id

    token = create_access_token(user.id)

    return {
        "token": token,
        "user": user.to_dict(),
        "invited_by": inviter.nickname if inviter else None,
    }


def get_user_downline(user_id: int, db: Session, level: int = 1) -> list:
    """获取用户的下级列表"""
    relations = db.query(ReferralRelation).filter(
        ReferralRelation.parent_id == user_id,
        ReferralRelation.level == level,
    ).all()
    child_ids = [r.child_id for r in relations]
    if not child_ids:
        return []
    users = db.query(User).filter(User.id.in_(child_ids)).all()
    return [u.to_dict() for u in users]
