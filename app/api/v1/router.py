from fastapi import APIRouter
from app.api.v1.endpoints import health, podcasts, episodes, discover

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(health.router)
api_v1_router.include_router(podcasts.router)
api_v1_router.include_router(episodes.router)
api_v1_router.include_router(discover.router)
