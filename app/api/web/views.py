from typing import Optional
from fastapi import APIRouter, Request, Form, Depends, HTTPException, BackgroundTasks
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.core.database import get_session
from app.core.logging import logger
from app.models.podcast import Podcast, Episode
from app.services.podcast_service import (
    get_all_podcasts,
    get_podcast_by_id,
    get_podcast_episodes,
    get_episode_by_id,
    delete_podcast_by_id,
    search_episodes,
    get_chronological_feed,
    get_up_next_queue,
    get_random_episode,
    get_random_podcast,
)
from app.services.itunes_service import search_itunes
from app.services.rss_ingestion import upsert_podcast_from_feed
from app.tasks.background import refresh_all_feeds_task

web_router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory=settings.TEMPLATES_DIR)


def format_date(value):
    if not value:
        return ""
    try:
        return value.strftime("%b %d, %Y")
    except Exception:
        return str(value)


templates.env.filters["date"] = format_date


@web_router.get("/library")
async def index_view(
    request: Request,
    msg: Optional[str] = None,
    session: AsyncSession = Depends(get_session)
):
    """Favorites Library View."""
    podcasts = await get_all_podcasts(session)
    flash = None
    if msg == "added":
        flash = "Podcast added to your library!"
    elif msg == "removed":
        flash = "Podcast removed from library."
    elif msg == "refreshed":
        flash = "Feeds are being updated in the background."
    elif msg:
        flash = msg

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"podcasts": podcasts, "flash": flash}
    )


@web_router.get("/")
async def landing_view(request: Request):
    """Dynamic 3D Scrollable Interactive Landing Page."""
    return templates.TemplateResponse(
        request=request,
        name="landing.html",
        context={}
    )


@web_router.post("/add")
async def add_feed_view(
    rss_url: str = Form(...),
    session: AsyncSession = Depends(get_session)
):
    """Subscribe to RSS feed form handler."""
    try:
        await upsert_podcast_from_feed(rss_url.strip(), session)
        return RedirectResponse(url="/library?msg=added", status_code=303)
    except Exception as e:
        logger.error("Failed to add feed %s: %s", rss_url, e)
        return RedirectResponse(url=f"/discover?error={str(e)}", status_code=303)


@web_router.post("/podcast/{podcast_id}/delete")
async def delete_podcast_view(
    podcast_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Unsubscribe / delete podcast handler."""
    deleted = await delete_podcast_by_id(session, podcast_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Podcast not found")
    return RedirectResponse(url="/library?msg=removed", status_code=303)


@web_router.get("/refresh")
async def refresh_all_view(background_tasks: BackgroundTasks):
    """Triggers background feed refresh for all subscriptions."""
    background_tasks.add_task(refresh_all_feeds_task)
    return RedirectResponse(url="/library?msg=refreshed", status_code=303)


@web_router.get("/podcast/{podcast_id}")
async def podcast_detail_view(
    podcast_id: int,
    request: Request,
    session: AsyncSession = Depends(get_session)
):
    """Podcast details and episode list view."""
    podcast = await get_podcast_by_id(session, podcast_id)
    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")
    episodes = await get_podcast_episodes(session, podcast_id)
    return templates.TemplateResponse(
        request=request,
        name="podcast.html",
        context={"podcast": podcast, "episodes": episodes}
    )


@web_router.get("/podcast/{podcast_id}/refresh")
async def refresh_single_podcast_view(
    podcast_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Refresh single podcast feed view."""
    podcast = await get_podcast_by_id(session, podcast_id)
    if not podcast:
        raise HTTPException(status_code=404, detail="Podcast not found")
    try:
        await upsert_podcast_from_feed(podcast.rss_url, session)
    except Exception as e:
        logger.error("Error refreshing podcast %d: %s", podcast_id, e)
    return RedirectResponse(url=f"/podcast/{podcast_id}", status_code=303)


@web_router.get("/search")
async def search_view(
    request: Request,
    q: Optional[str] = None,
    session: AsyncSession = Depends(get_session)
):
    """Search episodes and podcasts."""
    if not q or not q.strip():
        return templates.TemplateResponse(
            request=request,
            name="search.html",
            context={"q": "", "episodes": [], "podcasts": {}}
        )

    episodes, podcast_map = await search_episodes(session, query=q, limit=60)
    return templates.TemplateResponse(
        request=request,
        name="search.html",
        context={"q": q, "episodes": episodes, "podcasts": podcast_map}
    )


@web_router.get("/discover")
async def discover_view(
    request: Request,
    q: Optional[str] = None,
    error: Optional[str] = None,
    session: AsyncSession = Depends(get_session)
):
    """Global iTunes podcast search view."""
    results = []
    err = error
    if q and q.strip():
        try:
            results = await search_itunes(term=q.strip())
            stmt = select(Podcast.rss_url)
            res = await session.exec(stmt)
            existing_urls = set(res.all())
            for item in results:
                if item.feed_url and item.feed_url in existing_urls:
                    item.exists = True
        except Exception as ex:
            err = f"Discovery search failed: {ex}"

    return templates.TemplateResponse(
        request=request,
        name="discover.html",
        context={"q": q or "", "results": results, "error": err}
    )


@web_router.get("/feed")
async def feed_view(
    request: Request,
    page: int = 1,
    per_page: int = 24,
    session: AsyncSession = Depends(get_session)
):
    """Chronological episode feed view."""
    episodes, podcast_map, has_next, total_count = await get_chronological_feed(
        session, page=page, per_page=per_page
    )
    return templates.TemplateResponse(
        request=request,
        name="feed.html",
        context={
            "episodes": episodes,
            "podcasts": podcast_map,
            "page": page,
            "next_page": page + 1 if has_next else None,
            "prev_page": page - 1 if page > 1 else None,
            "total_count": total_count,
        }
    )


@web_router.get("/episode/{episode_id}")
async def watch_episode_view(
    episode_id: int,
    request: Request,
    session: AsyncSession = Depends(get_session)
):
    """Immersive episode playback & queue view."""
    episode = await get_episode_by_id(session, episode_id)
    if not episode:
        raise HTTPException(status_code=404, detail="Episode not found")
    podcast = episode.podcast
    up_next = await get_up_next_queue(session, current_episode_id=episode_id, limit=15)
    
    # Podcast map for up-next episodes
    p_ids = {ep.podcast_id for ep in up_next}
    p_res = await session.exec(select(Podcast).where(Podcast.id.in_(p_ids)))
    podcasts_map = {p.id: p for p in p_res.all()}
    if podcast:
        podcasts_map[podcast.id] = podcast

    return templates.TemplateResponse(
        request=request,
        name="watch.html",
        context={
            "episode": episode,
            "podcast": podcast,
            "up_next": up_next,
            "podcasts": podcasts_map,
        }
    )


@web_router.get("/random")
async def random_default_view():
    return RedirectResponse(url="/random/episode", status_code=303)


@web_router.get("/random/episode")
async def random_episode_view(session: AsyncSession = Depends(get_session)):
    episode = await get_random_episode(session)
    if not episode:
        return RedirectResponse(url="/discover?error=No favorites yet—add some first", status_code=303)
    return RedirectResponse(url=f"/episode/{episode.id}", status_code=303)


@web_router.get("/random/podcast")
async def random_podcast_view(session: AsyncSession = Depends(get_session)):
    podcast = await get_random_podcast(session)
    if not podcast:
        return RedirectResponse(url="/discover?error=No favorites yet—add some first", status_code=303)
    return RedirectResponse(url=f"/podcast/{podcast.id}", status_code=303)
