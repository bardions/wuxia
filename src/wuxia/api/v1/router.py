"""API v1 router — aggregates all v1 resource routers."""

from fastapi import APIRouter

from wuxia.api.v1 import admin_events, auth, realm, sects, simulation

router = APIRouter()
router.include_router(auth.router)
router.include_router(simulation.router)
router.include_router(admin_events.router)
router.include_router(sects.router, prefix="/sects", tags=["sects"])
router.include_router(realm.router)
