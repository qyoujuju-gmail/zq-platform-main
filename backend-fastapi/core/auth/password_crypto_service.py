#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
登录密码传输加密：RSA-OAEP + 时间戳防重放
明文载荷格式：JSON {"p":"<password>","t":<unix_ms>}
"""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import time
from typing import Optional, Tuple

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from fastapi import HTTPException, status

from app.config import settings
from utils.redis import RedisClient

logger = logging.getLogger(__name__)

# 单 key 原子存储公私钥，避免多 worker 竞态导致公私钥不一致
_REDIS_KEYPAIR = "auth:login_rsa:keypair"
_REDIS_REPLAY_PREFIX = "auth:login_pwd_replay:"

# RSA-2048 + OAEP-SHA256 最大明文约 190 字节
_RSA_OAEP_MAX_PLAINTEXT = 190

_cached_private = None
_cached_public_pem: Optional[str] = None


def _max_age_seconds() -> int:
    return int(getattr(settings, "LOGIN_PASSWORD_ENCRYPT_MAX_AGE_SECONDS", 120) or 120)


def _max_age_ms() -> int:
    return _max_age_seconds() * 1000


async def is_encrypt_enabled() -> bool:
    """优先使用安全配置-密码配置（Redis 同步），否则回退环境变量默认值。"""
    try:
        from core.auth.password_config_service import PasswordConfigService

        return await PasswordConfigService.is_login_password_encrypt_enabled_async()
    except Exception:
        return bool(getattr(settings, "LOGIN_PASSWORD_ENCRYPT_ENABLED", False))


def normalize_pem(pem: Optional[str]) -> str:
    """兼容环境变量中的字面量 \\n。"""
    if not pem:
        return ""
    text = pem.strip().strip('"').strip("'")
    if "\\n" in text and "\n" not in text:
        text = text.replace("\\n", "\n")
    return text.strip()


def _load_pem_private(pem: str):
    return serialization.load_pem_private_key(
        normalize_pem(pem).encode("utf-8"),
        password=None,
    )


def _public_pem_from_private(private_key) -> str:
    return private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")


def _generate_keypair() -> Tuple[str, str]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    public_pem = _public_pem_from_private(private_key)
    return private_pem, public_pem


def _keypair_payload(private_pem: str, public_pem: str) -> str:
    return json.dumps(
        {"private": private_pem, "public": public_pem},
        ensure_ascii=False,
    )


def _parse_keypair_payload(raw) -> Optional[Tuple[str, str]]:
    if not raw:
        return None
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    try:
        data = json.loads(raw)
        private_pem = data.get("private") or ""
        public_pem = data.get("public") or ""
        if private_pem and public_pem:
            return private_pem, public_pem
    except Exception:
        logger.warning("Invalid login RSA keypair payload in Redis")
    return None


async def _ensure_keypair() -> Tuple[object, str]:
    """返回 (private_key, public_pem)，优先配置，其次 Redis，否则生成并原子写入 Redis。"""
    global _cached_private, _cached_public_pem

    if _cached_private is not None and _cached_public_pem:
        return _cached_private, _cached_public_pem

    cfg_private = normalize_pem(getattr(settings, "LOGIN_RSA_PRIVATE_KEY_PEM", None))
    cfg_public = normalize_pem(getattr(settings, "LOGIN_RSA_PUBLIC_KEY_PEM", None))

    if cfg_private:
        private_key = _load_pem_private(cfg_private)
        public_pem = cfg_public or _public_pem_from_private(private_key)
        _cached_private = private_key
        _cached_public_pem = public_pem
        return private_key, public_pem

    redis = await RedisClient.get_client()
    parsed = _parse_keypair_payload(await redis.get(_REDIS_KEYPAIR))

    # 兼容首版分拆存储的公私钥
    if not parsed:
        legacy_private = await redis.get("auth:login_rsa:private_pem")
        legacy_public = await redis.get("auth:login_rsa:public_pem")
        if isinstance(legacy_private, bytes):
            legacy_private = legacy_private.decode("utf-8")
        if isinstance(legacy_public, bytes):
            legacy_public = legacy_public.decode("utf-8")
        if legacy_private and legacy_public:
            parsed = (legacy_private, legacy_public)
            await redis.set(
                _REDIS_KEYPAIR,
                _keypair_payload(legacy_private, legacy_public),
                nx=True,
            )

    if parsed:
        private_pem, public_pem = parsed
        private_key = _load_pem_private(private_pem)
        _cached_private = private_key
        _cached_public_pem = public_pem
        return private_key, public_pem

    private_pem, public_pem = _generate_keypair()
    payload = _keypair_payload(private_pem, public_pem)
    # SET NX：多 worker 竞态时以先写入的完整密钥对为准
    set_ok = await redis.set(_REDIS_KEYPAIR, payload, nx=True)
    if not set_ok:
        parsed = _parse_keypair_payload(await redis.get(_REDIS_KEYPAIR))
        if not parsed:
            # 极端情况：写入失败且读不到，强制覆盖一次
            await redis.set(_REDIS_KEYPAIR, payload)
        else:
            private_pem, public_pem = parsed

    private_key = _load_pem_private(private_pem)
    _cached_private = private_key
    _cached_public_pem = public_pem
    return private_key, public_pem


async def get_public_key_info() -> dict:
    enabled = await is_encrypt_enabled()
    max_age = _max_age_seconds()
    if not enabled:
        return {
            "enabled": False,
            "publicKey": "",
            "algorithm": "RSA-OAEP-SHA256",
            "maxAgeSeconds": max_age,
        }
    _, public_pem = await _ensure_keypair()
    return {
        "enabled": True,
        "publicKey": public_pem,
        "algorithm": "RSA-OAEP-SHA256",
        "maxAgeSeconds": max_age,
    }


def _b64decode(data: str) -> bytes:
    padded = data.strip().replace("\n", "").replace("\r", "").replace(" ", "")
    # 兼容标准 base64 与 urlsafe
    rem = len(padded) % 4
    if rem:
        padded += "=" * (4 - rem)
    try:
        return base64.b64decode(padded, validate=False)
    except Exception:
        return base64.urlsafe_b64decode(padded)


async def _assert_not_replay(ciphertext: str) -> None:
    digest = hashlib.sha256(ciphertext.encode("utf-8")).hexdigest()
    key = f"{_REDIS_REPLAY_PREFIX}{digest}"
    redis = await RedisClient.get_client()
    ttl = _max_age_seconds() + 60
    ok = await redis.set(key, "1", nx=True, ex=ttl)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="登录凭证已失效，请重试",
        )


async def decrypt_login_password(encrypted_password: str) -> str:
    """
    解密前端传来的密码密文。
    开启加密时必须为合法密文；关闭时原样返回。
    顺序：解密 → 校验载荷/时间窗 → 防重放（避免无效密文占用重放缓存）。
    """
    if not encrypted_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="密码不能为空",
        )

    if not await is_encrypt_enabled():
        return encrypted_password

    private_key, _ = await _ensure_keypair()
    try:
        raw = _b64decode(encrypted_password)
        plaintext = private_key.decrypt(
            raw,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        ).decode("utf-8")
    except Exception:
        logger.warning("Failed to decrypt login password")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="密码解密失败，请刷新页面后重试",
        )

    try:
        payload = json.loads(plaintext)
        password = payload.get("p")
        ts = payload.get("t")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="密码格式无效，请刷新页面后重试",
        )

    if not isinstance(password, str) or not password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="密码不能为空",
        )
    if not isinstance(ts, (int, float)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="登录凭证无效，请重试",
        )

    now_ms = int(time.time() * 1000)
    if abs(now_ms - int(ts)) > _max_age_ms():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="登录凭证已过期，请重试",
        )

    # 校验通过后再写入防重放，避免垃圾/错误密文污染缓存
    await _assert_not_replay(encrypted_password)

    return password


# 供前端/测试参考
RSA_OAEP_MAX_PLAINTEXT = _RSA_OAEP_MAX_PLAINTEXT
