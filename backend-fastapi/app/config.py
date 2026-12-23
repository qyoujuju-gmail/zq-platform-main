import os
from pathlib import Path
from typing import Literal, Optional
from urllib.parse import quote_plus

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _load_app_version() -> str:
    """产品版本：环境变量 APP_VERSION > VERSION 文件 > 默认值。SemVer，不含 v 前缀。"""
    env_ver = os.getenv("APP_VERSION", "").strip()
    if env_ver:
        return env_ver.lstrip("vV")
    here = Path(__file__).resolve()
    for candidate in (
        Path("/app/VERSION"),
        here.parents[1] / "VERSION",
        here.parents[2] / "VERSION",
    ):
        try:
            text = candidate.read_text(encoding="utf-8").strip()
            if text:
                return text.lstrip("vV")
        except OSError:
            continue
    return "2.1.0"


class Settings(BaseSettings):
    """应用配置"""
    # 环境标识
    ENV: Literal["dev", "uat", "prod"] = "dev"
    DEBUG: bool = False
    
    # 应用配置
    APP_NAME: str = "FastAPI Demo"
    APP_VERSION: str = _load_app_version()
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    
    # 数据库配置
    DB_TYPE: Literal["postgresql", "mysql", "sqlserver", "dameng"] = "postgresql"  # 数据库类型
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_USER: str = "postgres"
    DB_PASSWORD: str = ""
    DB_NAME: str = "fastapi_db"
    # 平台库 schema（可选；达梦未配置时回退为 DB_USER 大写）
    DB_SCHEMA: str = ""
    
    # 数据库连接URL（可手动配置，否则根据 DB_TYPE 自动拼接）
    DATABASE_URL: Optional[str] = None
    
    # 分页配置
    PAGE_SIZE: int = 20
    PAGE_MAX_SIZE: int = 500
    
    # 时区配置（IANA时区名称，如 Asia/Shanghai, America/New_York, UTC 等）
    TIMEZONE: str = "Asia/Shanghai"
    
    # Redis配置
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0
    REDIS_URL: Optional[str] = None
    
    # 缓存配置
    CACHE_DEFAULT_EXPIRE: int = 300  # 默认缓存过期时间（秒）
    CACHE_PREFIX: str = "fastapi:"  # 缓存key前缀
    
    # JWT配置
    JWT_SECRET_KEY: str = "your-strong-secret-key-change-in-production"  # JWT密钥，生产环境必须修改
    JWT_ALGORITHM: str = "HS256"  # JWT算法
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # Access Token过期时间（分钟）
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30  # Refresh Token过期时间（天）
    ALLOW_MULTI_DEVICE_LOGIN: bool = True  # 是否允许多设备同时登录（False=单设备登录，新登录会踢掉旧设备）

    # 登录密码传输加密（RSA-OAEP）默认值；可被「系统配置 → 安全配置 → 密码配置」覆盖
    LOGIN_PASSWORD_ENCRYPT_ENABLED: bool = False
    LOGIN_PASSWORD_ENCRYPT_MAX_AGE_SECONDS: int = 120  # 密文时间戳有效窗口（秒）
    # 可选：显式配置 PEM；未配置时自动生成并缓存在 Redis（多 worker 共享）
    # 环境变量可用字面量 \n 表示换行
    LOGIN_RSA_PRIVATE_KEY_PEM: Optional[str] = None
    LOGIN_RSA_PUBLIC_KEY_PEM: Optional[str] = None

    # 文件存储配置
    FILE_STORAGE_TYPE: str = "minio"  # local/oss/minio/azure
    FILE_STORAGE_LOCAL_PATH: Optional[str] = None  # 本地存储路径
    # OSS配置
    OSS_ENDPOINT: Optional[str] = None
    OSS_ACCESS_KEY_ID: Optional[str] = None
    OSS_ACCESS_KEY_SECRET: Optional[str] = None
    OSS_BUCKET_NAME: Optional[str] = None
    # Minio配置
    MINIO_ENDPOINT: Optional[str] = None
    MINIO_ACCESS_KEY: Optional[str] = None
    MINIO_SECRET_KEY: Optional[str] = None
    MINIO_BUCKET_NAME: Optional[str] = None
    MINIO_SECURE: bool = False
    # 浏览器访问 MinIO 的前缀。一体机内 MinIO 只绑 127.0.0.1，预签名 URL 需改写到 Nginx /minio
    MINIO_PUBLIC_BASE_URL: Optional[str] = None
    # Azure配置
    AZURE_ACCOUNT_NAME: Optional[str] = None
    AZURE_ACCOUNT_KEY: Optional[str] = None
    AZURE_CONTAINER_NAME: Optional[str] = None

    # OnlyOffice Document Server（社区版）
    ONLYOFFICE_ENABLED: bool = False
    # 浏览器访问 DS：绝对地址，或 same-origin/auto（走 Web 同源 /onlyoffice 反代）
    ONLYOFFICE_DS_PUBLIC_URL: str = "same-origin"
    ONLYOFFICE_DS_INTERNAL_URL: Optional[str] = None  # 后端访问 DS；空则 http://onlyoffice
    ONLYOFFICE_JWT_SECRET: str = "onlyoffice-jwt-secret-change-me"
    ONLYOFFICE_JWT_ENABLED: bool = True
    # Document Server 回调/下载可达的 FastAPI 根地址（容器内如 http://backend:8000）
    ONLYOFFICE_CALLBACK_BASE_URL: str = "http://host.docker.internal:8000"
    # 浏览器加载头像等资源的 API 根（如 http://localhost/basic-api）；空则用 Origin+/basic-api
    ONLYOFFICE_BROWSER_API_BASE: Optional[str] = None
    BASE_URL: str = "http://localhost:8000"  # 对外 API 基址（兼容已有用法）

    # OAuth配置
    GRANT_ADMIN_TO_OAUTH_USER: bool = True  # 是否给OAuth用户授予管理员权限
    OAUTH_DEFAULT_DEPT_ID: Optional[str] = 'fbsamU5f2VNtjAJhpGJdy'  # OAuth用户默认部门ID
    # Gitee OAuth
    GITEE_CLIENT_ID: Optional[str] = None
    GITEE_CLIENT_SECRET: Optional[str] = None
    GITEE_REDIRECT_URI: Optional[str] = 'https://explorer.zq-platform.cn/oauth/gitee/callback'
    # GitHub OAuth
    GITHUB_CLIENT_ID: Optional[str] = None
    GITHUB_CLIENT_SECRET: Optional[str] = None
    GITHUB_REDIRECT_URI: Optional[str] = 'https://explorer.zq-platform.cn/oauth/github/callback'
    # QQ OAuth
    QQ_APP_ID: Optional[str] = None
    QQ_APP_KEY: Optional[str] = None
    QQ_REDIRECT_URI: Optional[str] = 'https://explorer.zq-platform.cn/oauth/qq/callback'
    # Google OAuth
    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None
    GOOGLE_REDIRECT_URI: Optional[str] = 'https://explorer.zq-platform.cn/oauth/google/callback'
    # 微信 OAuth
    WECHAT_APP_ID: Optional[str] = None
    WECHAT_APP_SECRET: Optional[str] = None
    WECHAT_REDIRECT_URI: Optional[str] = 'https://explorer.zq-platform.cn/oauth/wechat/callback'
    # Microsoft OAuth
    MICROSOFT_CLIENT_ID: Optional[str] = None
    MICROSOFT_CLIENT_SECRET: Optional[str] = None
    MICROSOFT_REDIRECT_URI: Optional[str] = 'https://explorer.zq-platform.cn/oauth/microsoft/callback'
    # 钉钉 OAuth
    DINGTALK_APP_ID: Optional[str] = None
    DINGTALK_APP_SECRET: Optional[str] = None
    DINGTALK_REDIRECT_URI: Optional[str] = 'https://localhost:5777/oauth/dingtalk/callback'
    DINGTALK_H5_REDIRECT_URI: Optional[str] = None
    # 飞书 OAuth
    FEISHU_APP_ID: Optional[str] = None
    FEISHU_APP_SECRET: Optional[str] = None
    FEISHU_REDIRECT_URI: Optional[str] = 'https://localhost:5777/oauth/feishu/callback'
    FEISHU_H5_REDIRECT_URI: Optional[str] = None
    # 企业微信 OAuth
    WECOM_CORP_ID: Optional[str] = None
    WECOM_AGENT_ID: Optional[str] = None
    WECOM_APP_SECRET: Optional[str] = None
    WECOM_REDIRECT_URI: Optional[str] = 'https://localhost:5777/oauth/wecom/callback'
    WECOM_H5_REDIRECT_URI: Optional[str] = None

    # SMTP 邮件配置
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 465
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_USE_TLS: bool = True
    SMTP_FROM_NAME: Optional[str] = None  # 发件人显示名称，默认使用 APP_NAME
    SMTP_FROM_EMAIL: Optional[str] = None  # 发件人邮箱，默认使用 SMTP_USER

    # 钉钉通知配置
    DINGTALK_WEBHOOK_URL: Optional[str] = None  # 群机器人 Webhook 地址
    DINGTALK_WEBHOOK_SECRET: Optional[str] = None  # 群机器人签名密钥
    DINGTALK_AGENT_ID: Optional[str] = None  # 企业内部应用 AgentId（工作通知需要）
    DINGTALK_CORP_ID: Optional[str] = None  # 企业 CorpId（工作通知需要）
    DINGTALK_TODO_PC_URL: Optional[str] = None  # 钉钉待办 PC 端跳转基础 URL
    DINGTALK_TODO_APP_URL: Optional[str] = None  # 钉钉待办移动端跳转基础 URL

    # 飞书通知配置
    FEISHU_WEBHOOK_URL: Optional[str] = None  # 群机器人 Webhook 地址
    FEISHU_WEBHOOK_SECRET: Optional[str] = None  # 群机器人签名密钥

    # 企业微信通知配置
    WECOM_WEBHOOK_URL: Optional[str] = None  # 群机器人 Webhook 地址

    # 微信公众号模板消息配置（复用 WECHAT_APP_ID / WECHAT_APP_SECRET）
    WECHAT_MP_TEMPLATE_ID: Optional[str] = None  # 模板消息 ID
    WECHAT_MP_URL: Optional[str] = None  # 模板消息点击跳转链接
    WECHAT_MP_MINI_APPID: Optional[str] = None  # 跳转小程序 appid（可选）
    WECHAT_MP_MINI_PAGE: Optional[str] = None  # 跳转小程序页面路径（可选）

    # 短信通知配置
    SMS_PROVIDER: Optional[str] = None  # 短信服务商: aliyun / tencent
    # 阿里云短信
    ALIYUN_SMS_ACCESS_KEY_ID: Optional[str] = None
    ALIYUN_SMS_ACCESS_KEY_SECRET: Optional[str] = None
    ALIYUN_SMS_SIGN_NAME: Optional[str] = None  # 短信签名
    ALIYUN_SMS_TEMPLATE_CODE: Optional[str] = None  # 短信模板编号
    # 腾讯云短信
    TENCENT_SMS_SECRET_ID: Optional[str] = None
    TENCENT_SMS_SECRET_KEY: Optional[str] = None
    TENCENT_SMS_SDK_APP_ID: Optional[str] = None  # 短信应用 SDKAppID
    TENCENT_SMS_SIGN_NAME: Optional[str] = None  # 短信签名
    TENCENT_SMS_TEMPLATE_ID: Optional[str] = None  # 短信模板 ID

    # 系统通知用户（用于聊天通知渠道的发送者）
    SYSTEM_NOTIFY_USER_ID: Optional[str] = None

    # 操作日志配置
    ENABLE_OPERATION_LOG: bool = True
    OPERATION_LOG_MAX_BODY_SIZE: int = 4096
    OPERATION_LOG_RETENTION_DAYS: int = 90

    # 向量数据库配置（Qdrant）
    VECTOR_STORE_TYPE: str = "qdrant"  # 向量存储类型
    QDRANT_HOST: str = "pro.fuadmin.cn"
    QDRANT_PORT: int = 6333
    QDRANT_GRPC_PORT: int = 6334
    QDRANT_API_KEY: Optional[str] = "9s7k8d2p9x8m7n6b5v4c3x2z1"
    QDRANT_PREFER_GRPC: bool = False

    # 全文检索配置（Elasticsearch）
    FULLTEXT_STORE_TYPE: str = "elasticsearch"
    ES_HOST: str = "localhost"
    ES_PORT: int = 9200
    ES_USERNAME: Optional[str] = None
    ES_PASSWORD: Optional[str] = None
    ES_INDEX_PREFIX: str = "zq_knowledge"
    ES_USE_SSL: bool = False

    # Web 知识库爬取
    WEB_CRAWLER_TIMEOUT: float = 30.0
    WEB_CRAWLER_MAX_PAGES: int = 50

    # 语音，ocr模型key（优先从数据库 LLMProvider qwen 提供商获取，此处作为兜底）
    DASHSCOPE_API_KEY: Optional[str] = None

    # 全局 AI 助手
    AI_ASSISTANT_ENABLED: Optional[str] = "false"
    AI_ASSISTANT_MODEL_ID: Optional[str] = None
    AI_ASSISTANT_AGENT_ID: Optional[str] = "builtin.platform"
    AI_ASSISTANT_KNOWLEDGE_BASE_IDS: Optional[str] = None
    AI_ASSISTANT_SYSTEM_PROMPT: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=f"env/{os.getenv('ENV', 'dev')}.env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @field_validator("DB_TYPE", mode="before")
    @classmethod
    def normalize_db_type_field(cls, value: object) -> str:
        from app.db_dialect import normalize_db_type

        if value is None:
            return "postgresql"
        return normalize_db_type(str(value))

    @field_validator(
        "LOGIN_RSA_PRIVATE_KEY_PEM",
        "LOGIN_RSA_PUBLIC_KEY_PEM",
        mode="before",
    )
    @classmethod
    def normalize_login_rsa_pem(cls, value: object) -> Optional[str]:
        if value is None:
            return None
        text = str(value).strip().strip('"').strip("'")
        if not text:
            return None
        if "\\n" in text and "\n" not in text:
            text = text.replace("\\n", "\n")
        return text

    @model_validator(mode="after")
    def build_urls(self) -> "Settings":
        """自动拼接DATABASE_URL和REDIS_URL"""
        if self.DB_TYPE == "dameng" and self.DB_PORT == 5432:
            self.DB_PORT = 5236

        if not self.DATABASE_URL:
            db_user = quote_plus(self.DB_USER)
            db_password = quote_plus(self.DB_PASSWORD)
            if self.DB_TYPE == "mysql":
                self.DATABASE_URL = (
                    f"mysql+aiomysql://{db_user}:{db_password}"
                    f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
                )
            elif self.DB_TYPE == "sqlserver":
                self.DATABASE_URL = (
                    f"mssql+aioodbc://{db_user}:{db_password}"
                    f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
                    f"?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes"
                )
            elif self.DB_TYPE == "dameng":
                # dmSQLAlchemy 将 URL 路径段作为连接 schema（非 PG 的 database/catalog）
                # 实例由 host:port 决定；DB_NAME 为实例标识（文档/运维），不写入 URL 路径
                schema_segment = (self.DB_SCHEMA or self.DB_USER or "").strip()
                db_segment = f"/{schema_segment}" if schema_segment else ""
                self.DATABASE_URL = (
                    f"dm+dmAsync://{db_user}:{db_password}"
                    f"@{self.DB_HOST}:{self.DB_PORT}{db_segment}"
                )
            else:
                self.DATABASE_URL = (
                    f"postgresql+asyncpg://{db_user}:{db_password}"
                    f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
                )
        if not self.REDIS_URL:
            if self.REDIS_PASSWORD:
                redis_password = quote_plus(self.REDIS_PASSWORD)
                self.REDIS_URL = (
                    f"redis://:{redis_password}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
                )
            else:
                self.REDIS_URL = f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return self


def get_settings() -> Settings:
    """根据环境变量加载对应的配置文件"""
    env = os.getenv("ENV", "dev")
    return Settings(_env_file=f"env/{env}.env")


settings = get_settings()
