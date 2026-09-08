import asyncio
from sqlmodel import select
from app.core.database import async_session_maker
from app.core.logging import logger
from app.models.podcast import Podcast
from app.services.rss_ingestion import upsert_podcast_from_feed


async def refresh_all_feeds_task():
    """Background task to refresh all subscribed podcast feeds concurrently with rate limiting."""
    logger.info("Starting background refresh for all podcast feeds...")
    async with async_session_maker() as session:
        result = await session.exec(select(Podcast))
        podcasts = list(result.all())

    if not podcasts:
        logger.info("No subscribed podcasts to refresh.")
        return

    # Semaphore to avoid overwhelming system with too many outbound network requests at once
    semaphore = asyncio.Semaphore(5)

    async def _refresh_one(p_id: int, rss_url: str, title: str):
        async with semaphore:
            try:
                async with async_session_maker() as worker_session:
                    _, new_count = await upsert_podcast_from_feed(rss_url, worker_session)
                    logger.info("Feed refreshed: '%s' (+%d new episodes)", title, new_count)
            except Exception as e:
                logger.warning("Background refresh failed for '%s' (%s): %s", title, rss_url, e)

    tasks = [_refresh_one(p.id, p.rss_url, p.title) for p in podcasts]
    await asyncio.gather(*tasks, return_exceptions=True)
    logger.info("Completed background refresh of %d podcast feeds.", len(podcasts))
