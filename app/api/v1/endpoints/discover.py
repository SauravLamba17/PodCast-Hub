from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.database import get_session
from app.models.podcast import Podcast
from app.models.schemas import ITunesSearchResult
from app.services.itunes_service import search_itunes

router = APIRouter(prefix="/discover", tags=["Discovery"])


@router.get("", response_model=List[ITunesSearchResult])
async def discover_podcasts(
    q: str = Query(..., min_length=1),
    limit: int = Query(24, ge=1, le=50),
    country: str = Query("us", max_length=2),
    session: AsyncSession = Depends(get_session)
):
    """
    Searches Apple iTunes Podcast directory globally and flags items already in your library.
    """
    results = await search_itunes(term=q, limit=limit, country=country)
    if not results:
        return []

    # Check local library for already subscribed RSS feeds
    stmt = select(Podcast.rss_url)
    res = await session.exec(stmt)
    existing_urls = set(res.all())

    for item in results:
        if item.feed_url and item.feed_url in existing_urls:
            item.exists = True

    return results
