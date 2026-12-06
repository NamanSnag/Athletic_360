"""API v1 route aggregation."""

from fastapi import APIRouter

from app.modules.sports_engine.router import router as sports_router

api_v1_router = APIRouter()
api_v1_router.include_router(sports_router)
