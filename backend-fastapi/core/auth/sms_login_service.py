#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
短信验证码登录服务
"""
import hashlib
import random
import re
import secrets
from datetime import datetime
from typing import Optional, Tuple
from zoneinfo import ZoneInfo

from fastapi import HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.sms import SMSSender
from core.auth.captcha_service import CaptchaService
from core.auth.login_config_service import LoginConfigService, SmsLoginConfig
from core.auth.login_guard_service import LoginGuardService
from core.login_log.service import LoginLogService
from core.role.model import Role
from core.user.model import User
from core.user.schema import UserCreate
from core.user.service import UserService
from utils.client_info import get_client_info
from utils.redis import RedisClient

MOBILE_PATTERN = re.compile(r"^1\d{10}$")
CODE_LENGTH = 6
CODE_TTL = 300
COOLDOWN_SECONDS = 60
DAILY_LIMIT = 10
IP_HOURLY_LIMIT = 20
MAX_VERIFY_ATTEMPTS = 5

UNIFORM_SEND_MESSAGE = "验证码已发送，请注意查收"
GENERIC_LOGIN_ERROR = "验证码错误或已过期"


def _redis_key(suffix: str) -> str:
    return f"sms_login:{suffix}"


def _hash_sms_code(mobile: str, code: str) -> str:
    pepper = settings.JWT_SECRET_KEY
    raw = f"{code}{pepper}{mobile}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _generate_code() -> str:
    return "".join(str(random.randint(0, 9)) for _ in range(CODE_LENGTH))


def _today_key() -> str:
    tz = ZoneInfo(settings.TIMEZONE)
    return datetime.now(tz).strftime("%Y%m%d")



class SmsLoginService:
    """短信登录发码与验码"""

    @classmethod
    def _validate_mobile(cls, mobile: str) -> str:
        mobile = (mobile or "").strip()
        if not MOBILE_PATTERN.match(mobile):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="手机号格式不正确",
            )
        return mobile

    @classmethod
    async def _check_send_rate_limits(
        cls,
        mobile: str,
        ip: str,
    ) -> None:
        redis = await RedisClient.get_client()

        cooldown_key = _redis_key(f"cooldown:{mobile}")
        if await redis.exists(cooldown_key):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="发送过于频繁，请稍后再试",
            )

        daily_key = _redis_key(f"daily:{mobile}:{_today_key()}")
        daily_count = int(await redis.get(daily_key) or 0)
        if daily_count >= DAILY_LIMIT:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="今日发送次数已达上限",
            )

        ip_key = _redis_key(f"ip:{ip}")
        ip_count = await redis.incr(ip_key)
        if ip_count == 1:
            await redis.expire(ip_key, 3600)
        if ip_count > IP_HOURLY_LIMIT:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="请求过于频繁，请稍后再试",
            )

    @classmethod
    async def _should_send_sms(
        cls,
        db: AsyncSession,
        mobile: str,
        config: SmsLoginConfig,
    ) -> bool:
        user = await UserService.get_by_mobile(db, mobile)
        if config["sms_login_policy"] == "auto_register":
            return True
        return user is not None

    @classmethod
    async def _apply_cooldown(cls, mobile: str) -> None:
        redis = await RedisClient.get_client()
        cooldown_key = _redis_key(f"cooldown:{mobile}")
        await redis.set(cooldown_key, "1", ex=COOLDOWN_SECONDS)

    @classmethod
    async def _incr_daily_count(cls, mobile: str) -> None:
        redis = await RedisClient.get_client()
        daily_key = _redis_key(f"daily:{mobile}:{_today_key()}")
        await redis.incr(daily_key)
        await redis.expire(daily_key, 86400)

    @classmethod
    async def _store_code_hash(cls, mobile: str, code: str) -> None:
        redis = await RedisClient.get_client()
        code_key = _redis_key(f"code:{mobile}")
        await redis.hset(
            code_key,
            mapping={
                "hash": _hash_sms_code(mobile, code),
                "attempts": "0",
            },
        )
        await redis.expire(code_key, CODE_TTL)

    @classmethod
    async def send_code(
        cls,
        request: Request,
        db: AsyncSession,
        mobile: str,
        captcha_id: Optional[str],
        captcha_code: Optional[str],
    ) -> str:
        """发送短信验证码，统一返回提示文案"""
        config = await LoginConfigService.assert_sms_login_enabled(db)
        LoginConfigService.validate_auto_register_config(config)

        mobile = cls._validate_mobile(mobile)
        threshold = await LoginConfigService.get_captcha_fail_threshold(db)
        if await LoginGuardService.is_captcha_required(mobile, threshold):
            if not captcha_id or not captcha_code:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="请先完成图形验证码",
                )
            await CaptchaService.assert_valid(captcha_id, captcha_code)

        if not await SMSSender.is_configured_async():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="短信服务未配置",
            )
        if not await SMSSender.is_login_template_configured_async():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="短信登录模板未配置",
            )

        client_info = get_client_info(request)
        await cls._check_send_rate_limits(mobile, client_info["login_ip"])

        # 无论是否实际发短信，通过校验后均施加冷却（防刷 / 防枚举高频探测）
        await cls._apply_cooldown(mobile)

        if await cls._should_send_sms(db, mobile, config):
            code = _generate_code()
            results = await SMSSender.send_login_code(mobile, code)
            if not results.get(mobile):
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="短信发送失败，请稍后重试",
                )
            await cls._store_code_hash(mobile, code)
            await cls._incr_daily_count(mobile)

        return UNIFORM_SEND_MESSAGE

    @classmethod
    async def _verify_code(cls, mobile: str, code: str) -> bool:
        redis = await RedisClient.get_client()
        code_key = _redis_key(f"code:{mobile}")
        stored = await redis.hgetall(code_key)
        if not stored or "hash" not in stored:
            return False

        attempts = int(stored.get("attempts") or 0)
        if attempts >= MAX_VERIFY_ATTEMPTS:
            await redis.delete(code_key)
            return False

        if stored["hash"] != _hash_sms_code(mobile, code.strip()):
            attempts += 1
            if attempts >= MAX_VERIFY_ATTEMPTS:
                await redis.delete(code_key)
            else:
                await redis.hset(code_key, "attempts", str(attempts))
            return False

        await redis.delete(code_key)
        return True

    @classmethod
    async def _username_taken(cls, db: AsyncSession, username: str) -> bool:
        """检查用户名是否已被占用（含软删除记录，避免唯一索引冲突）"""
        result = await db.execute(
            select(User.id).where(User.username == username).limit(1)
        )
        return result.scalar_one_or_none() is not None

    @classmethod
    async def _resolve_username(cls, db: AsyncSession, mobile: str) -> str:
        base = f"m_{mobile}"
        if not await cls._username_taken(db, base):
            return base
        suffix = secrets.token_hex(2)
        return f"{base}_{suffix}"

    @classmethod
    async def _find_user_by_mobile(cls, db: AsyncSession, mobile: str) -> Optional[User]:
        """按手机号查找，兼容自动注册用户名 m_{mobile} 的历史账号"""
        user = await UserService.get_by_mobile(db, mobile)
        if user:
            return user
        return await UserService.get_by_username(db, f"m_{mobile}")

    @classmethod
    async def _sync_auto_register_user(
        cls,
        db: AsyncSession,
        user: User,
        mobile: str,
        config: SmsLoginConfig,
    ) -> User:
        """补全手机号，并按配置升级超级管理员"""
        changed = False
        if not user.mobile:
            user.mobile = mobile
            changed = True
        if (
            LoginConfigService.is_superuser_auto_register(
                config["sms_auto_register_role_id"]
            )
            and not user.is_superuser
        ):
            user.is_superuser = True
            changed = True
        if changed:
            await db.commit()
            await db.refresh(user)
            from utils.user_info_cache import delete_cached_user_info

            await delete_cached_user_info(user.id)
        return user

    @classmethod
    async def _create_auto_register_user(
        cls,
        db: AsyncSession,
        data: UserCreate,
    ) -> Tuple[Optional[User], Optional[str]]:
        try:
            user, _ = await UserService.create(db, data)
            # 短信自动建号无登录上下文，创建人/修改人回填为用户自身
            if not user.sys_creator_id:
                user.sys_creator_id = user.id
                user.sys_modifier_id = user.id
                await db.commit()
                await db.refresh(user)
            return user, None
        except IntegrityError:
            await db.rollback()
            return None, "用户创建失败"
        except Exception:
            await db.rollback()
            return None, "用户创建失败"

    @classmethod
    async def _get_or_create_user(
        cls,
        db: AsyncSession,
        mobile: str,
        config: SmsLoginConfig,
    ) -> Tuple[Optional[User], Optional[str]]:
        user = await cls._find_user_by_mobile(db, mobile)
        if user:
            if config["sms_login_policy"] == "auto_register":
                user = await cls._sync_auto_register_user(db, user, mobile, config)
            return user, None

        if config["sms_login_policy"] != "auto_register":
            return None, "用户不存在"

        role_id = config["sms_auto_register_role_id"]


        username = await cls._resolve_username(db, mobile)

        if LoginConfigService.is_superuser_auto_register(role_id):
            return await cls._create_auto_register_user(
                db,
                UserCreate(
                    username=username,
                    mobile=mobile,
                    name=mobile,
                    is_superuser=True,
                ),
            )

        result = await db.execute(
            select(Role).where(
                Role.id == role_id,
                Role.is_deleted == False,  # noqa: E712
                Role.status == True,  # noqa: E712
            )
        )
        if not result.scalar_one_or_none():
            return None, "默认角色无效"

        return await cls._create_auto_register_user(
            db,
            UserCreate(
                username=username,
                mobile=mobile,
                name=mobile,
                role_ids=[role_id],
            ),
        )

    @classmethod
    async def _assert_user_active(cls, user: User) -> Optional[str]:
        if not user.is_active:
            return "用户已被禁用"
        if user.user_status != 1:
            return {0: "用户已禁用", 2: "用户已锁定"}.get(user.user_status, "用户状态异常")
        return None

    @classmethod
    async def login(
        cls,
        request: Request,
        db: AsyncSession,
        mobile: str,
        code: str,
    ) -> User:
        """验证码登录，返回已认证用户"""
        config = await LoginConfigService.assert_sms_login_enabled(db)
        LoginConfigService.validate_auto_register_config(config)
        mobile = cls._validate_mobile(mobile)
        client_info = get_client_info(request)

        if not await cls._verify_code(mobile, code):
            threshold = await LoginConfigService.get_captcha_fail_threshold(db)
            fail_count = await LoginGuardService.record_failure(mobile)
            captcha_required = LoginGuardService.is_captcha_required_for_count(
                fail_count, threshold
            )
            await LoginLogService.record_login(
                db=db,
                username=mobile,
                status=0,
                login_ip=client_info["login_ip"],
                failure_reason=7,
                failure_message="验证码错误或已过期",
                user_agent=client_info["user_agent"],
                browser_type=client_info["browser_type"],
                os_type=client_info["os_type"],
                device_type=client_info["device_type"],
                login_type="sms",
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "message": GENERIC_LOGIN_ERROR,
                    "captchaRequired": captcha_required,
                },
            )

        user, internal_error = await cls._get_or_create_user(db, mobile, config)
        if not user:
            await db.rollback()
            await LoginLogService.record_login(
                db=db,
                username=mobile,
                status=0,
                login_ip=client_info["login_ip"],
                failure_reason=7,
                failure_message=internal_error or "登录失败",
                user_agent=client_info["user_agent"],
                browser_type=client_info["browser_type"],
                os_type=client_info["os_type"],
                device_type=client_info["device_type"],
                login_type="sms",
            )
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=GENERIC_LOGIN_ERROR,
            )

        status_error = await cls._assert_user_active(user)
        if status_error:
            failure_reason = 3 if user.user_status == 0 or not user.is_active else 4
            await LoginLogService.record_login(
                db=db,
                username=user.username,
                user_id=user.id,
                status=0,
                login_ip=client_info["login_ip"],
                failure_reason=failure_reason,
                failure_message=status_error,
                user_agent=client_info["user_agent"],
                browser_type=client_info["browser_type"],
                os_type=client_info["os_type"],
                device_type=client_info["device_type"],
                login_type="sms",
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=status_error,
            )

        await LoginGuardService.clear_failures(mobile)
        return user
