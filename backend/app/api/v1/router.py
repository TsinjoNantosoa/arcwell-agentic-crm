from fastapi import APIRouter

from app.api.v1 import ai, approvals, auth, crm, platform

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(crm.router)
api_router.include_router(ai.router)
api_router.include_router(approvals.router)
api_router.include_router(platform.router)
