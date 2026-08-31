import utils.openapi_patch  # noqa: F401  # FastAPI OpenAPI schema 兼容性补丁，必须在首行导入

from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Depends
from fastapi.security import OAuth2PasswordBearer

from app.config import settings
from utils.redis import RedisClient
from zq_demo.router import router as zq_demo_router
from core.router import router as core_router
from ai_platform.router import router as ai_platform_router
from scheduler.router import router as scheduler_router
from online_dev.router import router as online_form_router
from zq_smart_table.router import router as smart_table_router
from core.websocket.router import router as websocket_router
from utils.auth_middleware import AuthPermissionMiddleware
from utils.operation_log_middleware import OperationLogMiddleware


# 全局OAuth2方案，用于Swagger显示小锁图标
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/core/auth/login/oauth2", auto_error=False)


async def register_published_forms():
    """启动时注册已发布的表单资源类型"""
    from app.database import AsyncSessionLocal
    from online_dev.form_manager.service import FormService

    async with AsyncSessionLocal() as db:
        await FormService.register_published_forms_to_registry(db)


async def clean_expired_export_tasks():
    """清理过期的导出任务文件（APScheduler 定时任务，必须是模块级函数）"""
    try:
        from app.database import AsyncSessionLocal
        async with AsyncSessionLocal() as clean_db:
            from zq_smart_table.model import SmartExportTask
            from sqlalchemy import select
            result = await clean_db.execute(
                select(SmartExportTask).where(
                    SmartExportTask.expired_at < datetime.now(),
                    SmartExportTask.is_deleted == False,  # noqa: E712
                )
            )
            expired = list(result.scalars().all())
            import os
            deleted_count = 0
            for t in expired:
                file_list = t.file_list or []
                for entry in file_list:
                    path = entry.get("download_url", "")
                    if path and os.path.exists(path):
                        try:
                            os.remove(path)
                        except OSError:
                            pass
                t.is_deleted = True
                deleted_count += 1
            await clean_db.commit()
            if deleted_count:
                import logging
                logging.getLogger(__name__).info(
                    f"清理了 {deleted_count} 个过期导出任务"
                )
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(
            f"清理过期导出任务失败: {e}"
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时注册已发布的表单资源类型
    await register_published_forms()

    # 预热系统配置到 Redis
    from app.config_manager import config_manager
    await config_manager.warmup()

    # 预热操作日志运行时配置
    from app.database import AsyncSessionLocal
    from core.operation_log.config_service import OperationLogConfigService
    async with AsyncSessionLocal() as db:
        await OperationLogConfigService.refresh(db)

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

            # 注册导出任务清理定时任务（每天凌晨3点清理过期文件）
            from apscheduler.triggers.cron import CronTrigger
            await scheduler.add_schedule(
                clean_expired_export_tasks,
                CronTrigger(hour=3, minute=0),
            )

            yield

            # 关闭时
            scheduler_service.set_running(False)
    else:
        yield

    # 关闭钉钉 Stream 连接
    await DingtalkStreamManager.stop()
    await RedisClient.close()

    from core.database_manager.service import close_all_manager_pools
    await close_all_manager_pools()


app = FastAPI(
    title=settings.APP_NAME,
    description="一个简单的FastAPI CRUD示例",
    version="1.0.0",
    debug=settings.DEBUG,
    lifespan=lifespan,
    swagger_ui_init_oauth={
        "usePkceWithAuthorizationCodeGrant": True,
    },
)

# 添加全局认证中间件（白名单内的路由无需认证）
app.add_middleware(AuthPermissionMiddleware)
# 操作日志中间件（需在认证中间件之后注册，以便读取用户信息）
app.add_middleware(OperationLogMiddleware)

# 注册路由（带全局OAuth2依赖，用于Swagger显示小锁图标）
app.include_router(zq_demo_router, prefix="/api/zq_demo", dependencies=[Depends(oauth2_scheme)])
app.include_router(core_router, prefix="/api/core", dependencies=[Depends(oauth2_scheme)])
app.include_router(ai_platform_router, prefix="/api/ai", dependencies=[Depends(oauth2_scheme)])
app.include_router(online_form_router, prefix="/api/online_dev", dependencies=[Depends(oauth2_scheme)])

app.include_router(smart_table_router, prefix="/api/smart-table", dependencies=[Depends(oauth2_scheme)])
app.include_router(scheduler_router, prefix="/api", dependencies=[Depends(oauth2_scheme)])
# WebSocket路由（不需要OAuth2依赖，WebSocket自己处理认证）
app.include_router(websocket_router)


@app.get("/", tags=["根路径"])
async def root():
    """API根路径"""
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "env": settings.ENV,
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=settings.DEBUG
    )
