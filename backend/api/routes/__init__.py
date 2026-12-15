"""Combined REST router under /api."""
from fastapi import APIRouter

from .catalog import router as catalog_router
from .health import router as health_router
from .planning import router as planning_router
from .sessions import router as sessions_router

router = APIRouter(prefix="/api")
router.include_router(health_router)
router.include_router(sessions_router)
router.include_router(catalog_router)
router.include_router(planning_router)
