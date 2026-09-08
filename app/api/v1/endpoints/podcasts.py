from typing import List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.database import get_session
from app.models.schemas import PodcastRead, PodcastCreate, PodcastDetailRead, FeedIngestResult, EpisodeRead
from app.services.podcast_service import (
    get_all_podcasts,
    get_podcast_by_id,
    get_podcast_episodes,
    delete_podcast_by_id,
)
from app.services.rss_ingestion import upsert_podcast_from_feed
from app.tasks.background import refresh_all_feeds_task

router = APIRouter(prefix="/podcasts", tags=["Podcasts"])


@router.get("", response_model=List[PodcastRead])
async def list_podcasts(session: AsyncSession = Depends(get_session)):
    """Retrieve all subscribed podcasts."""
    return await get_all_podcasts(session)


@router.post("", response_model=FeedIngestResult, status_code=status.HTTP_201_CREATED)
async def subscribe_podcast(
    payload: PodcastCreate,
    session: AsyncSession = Depends(get_session)
):
    """Subscribe to a new podcast via its RSS feed URL."""
    try:
        podcast, new_count = await upsert_podcast_from_feed(payload.rss_url, session)
        return FeedIngestResult(
            podcast=PodcastRead.model_validate(podcast),
            new_episodes_count=new_count,
            status="subscribed",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not parse or subscribe to feed: {e}"
        )


@router.get("/{podcast_id}", response_model=PodcastDetailRead)
async def get_podcast(
    podcast_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Retrieve a podcast by ID including its episode list."""
    podcast = await get_podcast_by_id(session, podcast_id)
    if not podcast:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Podcast not found")
    
    episodes = await get_podcast_episodes(session, podcast_id)
    return PodcastDetailRead(
        id=podcast.id,
        title=podcast.title,
        rss_url=podcast.rss_url,
        link=podcast.link,
        image_url=podcast.image_url,
        description=podcast.description,
        last_refreshed=podcast.last_refreshed,
        episodes=[EpisodeRead.model_validate(ep) for ep in episodes],
    )


@router.delete("/{podcast_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unsubscribe_podcast(
    podcast_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Unsubscribe from a podcast and delete all child episodes."""
    deleted = await delete_podcast_by_id(session, podcast_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Podcast not found")
    return None


@router.post("/{podcast_id}/refresh", response_model=FeedIngestResult)
async def refresh_single_podcast(
    podcast_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Manually refresh a specific podcast feed."""
    podcast = await get_podcast_by_id(session, podcast_id)
    if not podcast:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Podcast not found")
    
    try:
        updated_podcast, count = await upsert_podcast_from_feed(podcast.rss_url, session)
        return FeedIngestResult(
            podcast=PodcastRead.model_validate(updated_podcast),
            new_episodes_count=count,
            status="refreshed",
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to refresh feed: {e}"
        )


@router.post("/refresh-all", status_code=status.HTTP_202_ACCEPTED)
async def trigger_refresh_all(background_tasks: BackgroundTasks):
    """Triggers an asynchronous background job to refresh all subscribed feeds."""
    background_tasks.add_task(refresh_all_feeds_task)
    return {"message": "Background feed refresh started"}
