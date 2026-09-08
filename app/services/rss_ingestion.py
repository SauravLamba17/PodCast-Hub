import asyncio
from datetime import datetime
import time
import email.utils
from typing import Tuple, Optional, List, Any
import feedparser
import httpx
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.core.logging import logger
from app.models.podcast import Podcast, Episode


def _parse_published_date(entry) -> Optional[datetime]:
    """Safely extracts published datetime from feedparser entry."""
    try:
        if getattr(entry, "published_parsed", None):
            return datetime.fromtimestamp(time.mktime(entry.published_parsed))
        if getattr(entry, "updated_parsed", None):
            return datetime.fromtimestamp(time.mktime(entry.updated_parsed))
        if getattr(entry, "published", None):
            return email.utils.parsedate_to_datetime(entry.published)
    except Exception as e:
        logger.debug("Could not parse date for entry '%s': %s", getattr(entry, "title", "unknown"), e)
    return None


def _extract_audio_url(entry) -> Optional[str]:
    """Extracts valid direct audio stream URL from enclosures or links."""
    enclosures = getattr(entry, "enclosures", []) or []
    for encl in enclosures:
        href = encl.get("href")
        mime = encl.get("type", "")
        if href and (not mime or str(mime).startswith("audio") or "mp3" in href or "m4a" in href or "aac" in href):
            return href

    links = getattr(entry, "links", []) or []
    for link in links:
        if link.get("rel") == "enclosure" and link.get("href"):
            mime = link.get("type", "")
            if not mime or str(mime).startswith("audio") or "mp3" in link.get("href", ""):
                return link["href"]
    return None


async def fetch_feed_data(
    rss_url: str,
    etag: Optional[str] = None,
    last_modified: Optional[str] = None
) -> Tuple[Optional[Any], Optional[str], Optional[str], bool]:
    """
    Fetches raw XML feed with ETag & If-Modified-Since conditional caching.
    Returns: (parsed_feed_or_None, new_etag, new_last_modified, is_not_modified)
    """
    headers = {"User-Agent": f"PodcastHub/{settings.APP_VERSION} (+https://github.com/SauravLamba17/PodCast-Hub)"}
    if etag:
        headers["If-None-Match"] = etag
    if last_modified:
        headers["If-Modified-Since"] = last_modified

    async with httpx.AsyncClient(timeout=settings.RSS_FETCH_TIMEOUT_SECONDS, follow_redirects=True, headers=headers) as client:
        response = await client.get(rss_url)
        if response.status_code == 304:
            logger.info("Feed %s returned 304 (Not Modified). Skipping parse.", rss_url)
            return None, etag, last_modified, True

        response.raise_for_status()
        new_etag = response.headers.get("etag", etag)
        new_last_modified = response.headers.get("last-modified", last_modified)

        # Offload CPU-bound XML parsing to a separate worker thread
        feed = await asyncio.to_thread(feedparser.parse, response.content)
        return feed, new_etag, new_last_modified, False


async def ingest_feed_entries(feed: Any, podcast: Podcast, session: AsyncSession) -> int:
    """Ingests new episodes from a parsed feed into the database with duplicate prevention."""
    if not feed or not hasattr(feed, "entries"):
        return 0

    # Fetch existing GUIDs for this podcast in a single batch
    stmt = select(Episode.guid).where(Episode.podcast_id == podcast.id)
    result = await session.exec(stmt)
    existing_guids = set(result.all())

    new_episodes: List[Episode] = []
    for e in feed.entries:
        audio_url = _extract_audio_url(e)
        if not audio_url:
            continue

        guid = getattr(e, "id", None) or getattr(e, "guid", None) or getattr(e, "link", None) or audio_url
        if guid in existing_guids:
            continue

        published = _parse_published_date(e)
        description = getattr(e, "summary", None) or getattr(e, "description", None)
        title = getattr(e, "title", "Untitled Episode").strip()
        duration = getattr(e, "itunes_duration", None)
        link = getattr(e, "link", None)

        episode = Episode(
            podcast_id=podcast.id,
            title=title,
            audio_url=audio_url,
            link=link,
            description=description,
            published=published,
            duration=duration,
            guid=guid,
        )
        new_episodes.append(episode)
        existing_guids.add(guid)

    if new_episodes:
        session.add_all(new_episodes)
        await session.commit()
        logger.info("Ingested %d new episodes for podcast '%s' (ID: %s)", len(new_episodes), podcast.title, podcast.id)

    return len(new_episodes)


async def upsert_podcast_from_feed(rss_url: str, session: AsyncSession) -> Tuple[Podcast, int]:
    """
    Subscribes to or refreshes a podcast by its RSS URL.
    Returns the Podcast object and the count of newly ingested episodes.
    """
    # Check if podcast exists in database
    stmt = select(Podcast).where(Podcast.rss_url == rss_url)
    result = await session.exec(stmt)
    podcast = result.first()

    etag = podcast.etag if podcast else None
    last_mod = podcast.last_modified if podcast else None

    feed, new_etag, new_last_mod, not_modified = await fetch_feed_data(rss_url, etag=etag, last_modified=last_mod)

    if not_modified and podcast:
        podcast.last_refreshed = datetime.utcnow()
        session.add(podcast)
        await session.commit()
        return podcast, 0

    if not feed or (getattr(feed, "bozo", False) and not getattr(feed, "feed", None)):
        raise ValueError(f"Invalid or unreachable RSS feed: {rss_url}")

    feed_meta = getattr(feed, "feed", {})
    title = feed_meta.get("title", rss_url).strip()
    link = feed_meta.get("link")
    description = feed_meta.get("subtitle") or feed_meta.get("description")

    # Extract artwork
    image_url = None
    image = feed_meta.get("image")
    if isinstance(image, dict):
        image_url = image.get("href") or image.get("url")
    itunes_image = feed_meta.get("itunes_image")
    if not image_url and isinstance(itunes_image, dict):
        image_url = itunes_image.get("href")
    elif not image_url and isinstance(itunes_image, str):
        image_url = itunes_image

    if not podcast:
        podcast = Podcast(
            title=title,
            rss_url=rss_url,
            link=link,
            image_url=image_url,
            description=description,
            etag=new_etag,
            last_modified=new_last_mod,
            last_refreshed=datetime.utcnow(),
        )
        session.add(podcast)
        await session.commit()
        await session.refresh(podcast)
    else:
        podcast.title = title or podcast.title
        podcast.link = link or podcast.link
        podcast.image_url = image_url or podcast.image_url
        podcast.description = description or podcast.description
        podcast.etag = new_etag
        podcast.last_modified = new_last_mod
        podcast.last_refreshed = datetime.utcnow()
        session.add(podcast)
        await session.commit()

    new_count = await ingest_feed_entries(feed, podcast, session)
    return podcast, new_count
