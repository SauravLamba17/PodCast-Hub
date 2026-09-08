from typing import List, Optional, Tuple, Dict
from sqlmodel import select, or_, col, func
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.podcast import Podcast, Episode
from app.core.logging import logger


async def get_all_podcasts(session: AsyncSession) -> List[Podcast]:
    """Returns all subscribed podcasts ordered alphabetically by title."""
    stmt = select(Podcast).order_by(Podcast.title.asc())
    result = await session.exec(stmt)
    return list(result.all())


async def get_podcast_by_id(session: AsyncSession, podcast_id: int) -> Optional[Podcast]:
    """Fetches podcast by ID with all episodes eagerly loaded."""
    stmt = select(Podcast).where(Podcast.id == podcast_id).options(selectinload(Podcast.episodes))
    result = await session.exec(stmt)
    return result.first()


async def get_podcast_episodes(session: AsyncSession, podcast_id: int) -> List[Episode]:
    """Fetches all episodes for a specific podcast sorted by publication date descending."""
    stmt = (
        select(Episode)
        .where(Episode.podcast_id == podcast_id)
        .order_by(Episode.published.desc(), Episode.id.desc())
    )
    result = await session.exec(stmt)
    return list(result.all())


async def get_episode_by_id(session: AsyncSession, episode_id: int) -> Optional[Episode]:
    """Fetches episode by ID with its parent podcast."""
    stmt = select(Episode).where(Episode.id == episode_id).options(selectinload(Episode.podcast))
    result = await session.exec(stmt)
    return result.first()


async def delete_podcast_by_id(session: AsyncSession, podcast_id: int) -> bool:
    """Deletes a podcast and all associated episodes via cascade."""
    podcast = await session.get(Podcast, podcast_id)
    if not podcast:
        return False
    
    # Query and delete child episodes directly
    ep_stmt = select(Episode).where(Episode.podcast_id == podcast_id)
    result = await session.exec(ep_stmt)
    for ep in result.all():
        await session.delete(ep)
    
    await session.delete(podcast)
    await session.commit()
    logger.info("Deleted podcast ID: %d and all its child episodes", podcast_id)
    return True


async def search_episodes(
    session: AsyncSession,
    query: str,
    limit: int = 50,
    offset: int = 0
) -> Tuple[List[Episode], Dict[int, Podcast]]:
    """
    Performs database-level search on Episode title & description using SQL ILIKE.
    Returns matched episodes and a lookup dictionary of their parent podcasts.
    """
    if not query or not query.strip():
        return [], {}

    term = f"%{query.strip()}%"
    stmt = (
        select(Episode)
        .where(
            or_(
                col(Episode.title).ilike(term),
                col(Episode.description).ilike(term)
            )
        )
        .order_by(Episode.published.desc(), Episode.id.desc())
        .offset(offset)
        .limit(limit)
    )
    result = await session.exec(stmt)
    episodes = list(result.all())

    if not episodes:
        return [], {}

    # Fetch relevant parent podcasts
    podcast_ids = {ep.podcast_id for ep in episodes}
    p_stmt = select(Podcast).where(col(Podcast.id).in_(podcast_ids))
    p_res = await session.exec(p_stmt)
    podcast_map = {p.id: p for p in p_res.all()}

    return episodes, podcast_map


async def get_chronological_feed(
    session: AsyncSession,
    page: int = 1,
    per_page: int = 24
) -> Tuple[List[Episode], Dict[int, Podcast], bool, int]:
    """
    Fetches paginated episodes across all subscribed podcasts.
    Returns (episodes, podcast_map, has_next, total_count).
    """
    page = max(1, page)
    offset = (page - 1) * per_page

    # Count total
    count_stmt = select(func.count(Episode.id))
    total_count = (await session.exec(count_stmt)).one()

    stmt = (
        select(Episode)
        .order_by(Episode.published.desc(), Episode.id.desc())
        .offset(offset)
        .limit(per_page + 1)
    )
    result = await session.exec(stmt)
    raw_eps = list(result.all())

    has_next = len(raw_eps) > per_page
    episodes = raw_eps[:per_page]

    if not episodes:
        return [], {}, False, total_count

    podcast_ids = {ep.podcast_id for ep in episodes}
    p_stmt = select(Podcast).where(col(Podcast.id).in_(podcast_ids))
    p_res = await session.exec(p_stmt)
    podcast_map = {p.id: p for p in p_res.all()}

    return episodes, podcast_map, has_next, total_count


async def get_up_next_queue(session: AsyncSession, current_episode_id: int, limit: int = 15) -> List[Episode]:
    """Returns recent episodes for queue recommendation excluding the current one."""
    stmt = (
        select(Episode)
        .where(Episode.id != current_episode_id)
        .order_by(Episode.published.desc(), Episode.id.desc())
        .limit(limit)
    )
    result = await session.exec(stmt)
    return list(result.all())


async def get_random_episode(session: AsyncSession) -> Optional[Episode]:
    """Picks a random episode from existing library."""
    stmt = select(Episode).order_by(func.random()).limit(1)
    result = await session.exec(stmt)
    return result.first()


async def get_random_podcast(session: AsyncSession) -> Optional[Podcast]:
    """Picks a random podcast from existing library."""
    stmt = select(Podcast).order_by(func.random()).limit(1)
    result = await session.exec(stmt)
    return result.first()
