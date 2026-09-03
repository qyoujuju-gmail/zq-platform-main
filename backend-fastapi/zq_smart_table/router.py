from fastapi import APIRouter

from zq_smart_table.api import router as smart_table_api_router
from zq_smart_table.permission.api import router as permission_api_router

router = APIRouter()
router.include_router(smart_table_api_router)
router.include_router(permission_api_router)
