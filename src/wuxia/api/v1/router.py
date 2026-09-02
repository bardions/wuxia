"""API v1 router — aggregates all resource routers."""
from fastapi import APIRouter

from wuxia.api import public
from wuxia.api.v1 import admin_events, auth, sects, simulation

router = APIRouter()
router.include_router(public.router)
router.include_router(auth.router)
router.include_router(simulation.router)
router.include_router(admin_events.router)
router.include_router(sects.router,    prefix="/sects",      tags=["sects"])
