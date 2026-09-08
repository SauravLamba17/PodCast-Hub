from fastapi import APIRouter, Depends
from sqlmodel import select, text
from sqlmodel.ext.asyncio.session import AsyncSession
from app.core.database import get_session
from app.core.config import settings
from app.models.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check(session: AsyncSession = Depends(get_session)):
    """Health check endpoint verifying application and database connectivity."""
    db_status = "connected"
    try:
        await session.exec(select(1))
    except Exception as e:
        db_status = f"unhealthy: {e}"

    return HealthResponse(
        status="healthy" if db_status == "connected" else "degraded",
        version=settings.APP_VERSION,
        database=db_status,
    )
