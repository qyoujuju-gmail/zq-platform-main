import utils.openapi_patch  # noqa: F401  # FastAPI OpenAPI schema 兼容性补丁，必须在首行导入

from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends
from fastapi.security import OAuth2PasswordBearer

from app.config import settings
from utils.redis import RedisClient
from zq_demo.router import router as zq_demo_router
from core.router import router as core_router
from ai_platform.router import router as ai_platform_router
from ai_platform.mcp.server import mcp_lifespan, mount_mcp_app
from scheduler.router import router as scheduler_router
from online_dev.router import router as online_form_router
from zq_smart_table.router import router as smart_table_router
from core.websocket.router import router as websocket_router
from utils.auth_middleware import AuthPermissionMiddleware
from utils.operation_log_middleware import OperationLogMiddleware
from utils.path_normalize_middleware import StripTrailingSlashMiddleware


# 全局OAuth2方案，用于Swagger显示小锁图标
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/core/auth/login/oauth2", auto_error=False)


async def register_published_forms():
    """启动时注册已发布的表单资源类型"""
    from app.database import AsyncSessionLocal
    from online_dev.form_manager.service import FormService
    
    async with AsyncSessionLocal() as db:
        await FormService.register_published_forms_to_registry(db)


@asynccontextmanager
async def _app_lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时注册已发布的表单资源类型
    await register_published_forms()
    
    # 预热系统配置到 Redis
    from app.config_manager import config_manager
    await config_manager.warmup()

    # 预热操作日志运行时配置
    from app.database import AsyncSessionLocal
    from core.operation_log.config_service import OperationLogConfigService
    from core.auth.password_config_service import PasswordConfigService
    async with AsyncSessionLocal() as db:
        await OperationLogConfigService.refresh(db)
        await PasswordConfigService.refresh(db)

    # 初始化 Elasticsearch 全文检索索引
    try:
        from ai_platform.knowledge.fulltext_store import get_fulltext_store
        fulltext_store = get_fulltext_store()
        await fulltext_store.ensure_indices()
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"Elasticsearch 索引初始化失败（全文检索不可用）: {e}")
    
    # 启动钉钉 Stream 模式（长连接接收通讯变更事件）
    from core.dingtalk_sync.stream_client import DingtalkStreamManager
    try:
        await DingtalkStreamManager.start()
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"钉钉 Stream 启动失败（不影响主应用）: {e}")

    # 启动定时任务调度器 (APScheduler 4.x)
    if getattr(settings, 'ENABLE_SCHEDULER', True):
        from apscheduler import AsyncScheduler
        from scheduler.service import scheduler_service
        
        scheduler = AsyncScheduler()
        async with scheduler:
            await scheduler.start_in_background()
            scheduler_service.set_scheduler(scheduler)
            app.state.scheduler = scheduler
            
            # 加载数据库中的任务
            await scheduler_service.load_jobs_from_db()
            
            yield

            # 关闭时
            scheduler_service.set_running(False)
    else:
        yield

    # 关闭钉钉 Stream 连接
    await DingtalkStreamManager.stop()

    try:
        from ai_platform.knowledge.fulltext_store import get_fulltext_store
        fulltext_store = get_fulltext_store()
        if hasattr(fulltext_store, 'close'):
            await fulltext_store.close()
    except Exception:
        pass

    await RedisClient.close()

    from core.database_manager.service import close_all_manager_pools
    await close_all_manager_pools()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp_lifespan():
        async with _app_lifespan(app):
            yield


app = FastAPI(
    title=settings.APP_NAME,
    description="一个简单的FastAPI CRUD示例",
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan,
    redirect_slashes=False,
    swagger_ui_init_oauth={
        "usePkceWithAuthorizationCodeGrant": True,
    },
)

# 添加全局认证中间件（白名单内的路由无需认证）
app.add_middleware(AuthPermissionMiddleware)
# 操作日志中间件（需在认证中间件之后注册，以便读取用户信息）
app.add_middleware(OperationLogMiddleware)
# 兼容 /path 与 /path/（应用全局 redirect_slashes=False）
app.add_middleware(StripTrailingSlashMiddleware)

# 注册路由（带全局OAuth2依赖，用于Swagger显示小锁图标）
app.include_router(zq_demo_router, prefix="/api/zq_demo", dependencies=[Depends(oauth2_scheme)])
app.include_router(core_router, prefix="/api/core", dependencies=[Depends(oauth2_scheme)])
app.include_router(ai_platform_router, prefix="/api/ai", dependencies=[Depends(oauth2_scheme)])
app.include_router(online_form_router, prefix="/api/online_dev", dependencies=[Depends(oauth2_scheme)])

app.include_router(smart_table_router, prefix="/api/smart-table", dependencies=[Depends(oauth2_scheme)])
app.include_router(scheduler_router, prefix="/api", dependencies=[Depends(oauth2_scheme)])
# WebSocket路由（不需要OAuth2依赖，WebSocket自己处理认证）
app.include_router(websocket_router)
mount_mcp_app(app)


@app.get("/", tags=["根路径"])
async def root():
    """API根路径"""
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "version": settings.APP_VERSION,
        "env": settings.ENV,
        "docs": "/docs"
    }


@app.get("/health", tags=["健康检查"])
async def health():
    """存活探活，并返回产品版本。"""
    return {
        "status": "ok",
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "env": settings.ENV,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=settings.DEBUG
    )
