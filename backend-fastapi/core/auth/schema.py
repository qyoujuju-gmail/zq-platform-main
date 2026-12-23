#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Auth Schema - 认证相关Schema
"""
from datetime import datetime, date
from typing import Optional, List

from pydantic import BaseModel, ConfigDict, Field

from app.base_schema import CSTDatetime


class LoginRequest(BaseModel):
    """登录请求"""
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码（开启传输加密时为 RSA-OAEP Base64 密文）")
    captcha_id: Optional[str] = Field(None, description="图形验证码ID（失败3次后必填）")
    captcha_code: Optional[str] = Field(None, description="图形验证码（失败3次后必填）")


class LoginCaptchaStatusResponse(BaseModel):
    """登录验证码状态"""
    captchaRequired: bool = Field(..., description="是否需要图形验证码")


class LoginPublicKeyResponse(BaseModel):
    """登录密码加密公钥"""
    enabled: bool = Field(..., description="是否启用密码传输加密")
    publicKey: str = Field(default="", description="RSA 公钥 PEM（SubjectPublicKeyInfo）")
    algorithm: str = Field(default="RSA-OAEP-SHA256", description="加密算法")
    maxAgeSeconds: int = Field(default=120, description="密文时间戳有效窗口（秒）")


class PasswordPolicyResponse(BaseModel):
    """密码复杂度策略（供前端表单提示与校验）"""
    enableLoginPasswordEncrypt: bool = Field(default=False, description="登录密码传输加密")
    enablePasswordComplexity: bool = Field(default=False, description="是否启用密码复杂度")
    minLength: int = Field(default=8, description="最小长度")
    maxLength: int = Field(default=64, description="最大长度")
    requireUppercase: bool = Field(default=True, description="须包含大写字母")
    requireLowercase: bool = Field(default=True, description="须包含小写字母")
    requireDigit: bool = Field(default=True, description="须包含数字")
    requireSpecialChar: bool = Field(default=False, description="须包含特殊字符")
    forbidUsername: bool = Field(default=True, description="禁止包含用户名")


class TokenResponse(BaseModel):
    """Token响应"""
    accessToken: str = Field(..., description="访问令牌")
    refreshToken: str = Field(..., description="刷新令牌")
    tokenType: str = Field(default="bearer", description="令牌类型")
    expireTime: int = Field(..., description="访问令牌过期时间（秒）")


class RefreshTokenRequest(BaseModel):
    """刷新Token请求"""
    refresh_token: str = Field(..., description="刷新令牌")


class TokenData(BaseModel):
    """Token数据"""
    user_id: Optional[str] = None
    username: Optional[str] = None


class LoginUserInfo(BaseModel):
    """登录用户信息"""
    id: str
    username: str
    email: Optional[str] = None
    mobile: Optional[str] = None
    avatar: Optional[str] = None
    name: Optional[str] = None
    gender: int = 0
    gender_display: Optional[str] = None
    user_type: int = 1
    user_type_display: Optional[str] = None
    user_status: int = 1
    user_status_display: Optional[str] = None
    birthday: Optional[date] = None
    city: Optional[str] = None
    address: Optional[str] = None
    bio: Optional[str] = None
    is_superuser: bool = False
    is_active: bool = True
    dept_id: Optional[str] = None
    post_id: Optional[str] = None
    post_name: Optional[str] = None
    manager_id: Optional[str] = None
    role_ids: Optional[List[str]] = None
    last_login: Optional[CSTDatetime] = None
    last_login_ip: Optional[str] = None
    last_login_type: Optional[str] = None
    sort: int = 0
    is_deleted: bool = False
    sys_create_datetime: Optional[CSTDatetime] = None
    sys_update_datetime: Optional[CSTDatetime] = None
    
    model_config = ConfigDict(from_attributes=True)


class LoginResponse(BaseModel):
    """登录响应"""
    user: LoginUserInfo = Field(..., description="用户信息")
    token: TokenResponse = Field(..., description="令牌信息")


class CaptchaResponse(BaseModel):
    """图形验证码响应"""
    captchaId: str = Field(..., description="验证码ID")
    imageBase64: str = Field(..., description="验证码图片Base64")


class SmsSendCodeRequest(BaseModel):
    """发送短信验证码请求"""
    mobile: str = Field(..., description="手机号")
    captcha_id: Optional[str] = Field(None, description="图形验证码ID（连续失败3次后必填）")
    captcha_code: Optional[str] = Field(None, description="图形验证码（连续失败3次后必填）")


class SmsSendCodeResponse(BaseModel):
    """发送短信验证码响应"""
    message: str = Field(default="验证码已发送，请注意查收", description="提示信息")


class SmsLoginRequest(BaseModel):
    """短信验证码登录请求"""
    mobile: str = Field(..., description="手机号")
    code: str = Field(..., min_length=6, max_length=6, description="短信验证码")
