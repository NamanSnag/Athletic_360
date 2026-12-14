"""API v1 route aggregation."""

from fastapi import APIRouter

from app.modules.auth.router import router as auth_router
from app.modules.organizations.router import router as directory_router
from app.modules.profiles.router import approvals_router, profiles_router
from app.modules.sports_engine.router import router as sports_router
from app.modules.tournaments.router import router as tournaments_router

api_v1_router = APIRouter()
api_v1_router.include_router(sports_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(directory_router)
api_v1_router.include_router(profiles_router)
api_v1_router.include_router(approvals_router)
api_v1_router.include_router(tournaments_router)
