from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.database import get_session
from app.models.schemas import EpisodeRead
from app.services.podcast_service import (
    get_episode_by_id,
    get_chronological_feed,
    search_episodes,
    get_random_episode,
    get_up_next_queue,
)

router = APIRouter(prefix="/episodes", tags=["Episodes"])


@router.get("/feed", response_model=List[EpisodeRead])
async def get_feed(
    page: int = Query(1, ge=1),
    per_page: int = Query(24, ge=1, le=100),
    session: AsyncSession = Depends(get_session)
):
    """Retrieve chronological feed of recent episodes from all subscribed podcasts."""
    episodes, _, _, _ = await get_chronological_feed(session, page=page, per_page=per_page)
    return episodes


@router.get("/search", response_model=List[EpisodeRead])
async def search_endpoint(
    q: str = Query(..., min_length=1),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_session)
):
    """Search episodes by title or description using database-level full search."""
    episodes, _ = await search_episodes(session, query=q, limit=limit, offset=offset)
    return episodes


@router.get("/random", response_model=EpisodeRead)
async def random_episode_endpoint(session: AsyncSession = Depends(get_session)):
    """Fetch a random episode from the subscribed collection."""
    episode = await get_random_episode(session)
    if not episode:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No episodes found in library")
    return episode


@router.get("/{episode_id}", response_model=EpisodeRead)
async def get_episode(
    episode_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Retrieve details for a single episode."""
    episode = await get_episode_by_id(session, episode_id)
    if not episode:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Episode not found")
    return episode


@router.get("/{episode_id}/up-next", response_model=List[EpisodeRead])
async def up_next_endpoint(
    episode_id: int,
    limit: int = Query(15, ge=1, le=50),
    session: AsyncSession = Depends(get_session)
):
    """Get suggested 'Up Next' episodes based on current episode."""
    return await get_up_next_queue(session, current_episode_id=episode_id, limit=limit)
