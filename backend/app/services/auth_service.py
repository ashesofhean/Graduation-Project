"""用户认证服务"""

import hashlib
import os
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.utils.jwt import create_access_token
from app.utils.exceptions import ValidationError, UnauthorizedError


def hash_password(password: str) -> str:
    """SHA256 + salt 哈希密码"""
    salt = os.urandom(32).hex()
    hashed = hashlib.sha256((salt + password).encode()).hexdigest()
    return f"{salt}${hashed}"


def verify_password(plain: str, hashed: str) -> bool:
    """验证密码"""
    try:
        salt, expected = hashed.split("$", 1)
        actual = hashlib.sha256((salt + plain).encode()).hexdigest()
        return actual == expected
    except (ValueError, AttributeError):
        return False


class AuthService:
    def __init__(self, db: AsyncSession):
        self.repo = UserRepository(db)

    async def register(self, username: str, email: str, password: str) -> User:
        # 检查重名
        if await self.repo.get_by_username(username):
            raise ValidationError("用户名已存在")
        if await self.repo.get_by_email(email):
            raise ValidationError("邮箱已被注册")

        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
        )
        return await self.repo.create(user)

    async def login(self, username: str, password: str) -> dict:
        user = await self.repo.get_by_username(username)
        if not user:
            raise UnauthorizedError("用户名或密码错误")
        if not verify_password(password, user.password_hash):
            raise UnauthorizedError("用户名或密码错误")

        token = create_access_token(user.id, user.username)
        return {
            "access_token": token,
            "token_type": "bearer",
            "user_id": user.id,
            "username": user.username,
        }
