import asyncio
from typing import List, Dict, Any, Optional
import httpx
from app.core.config import settings
from app.core.logging import logger
from app.models.schemas import ITunesSearchResult


async def lookup_itunes_feed(client: httpx.AsyncClient, collection_id: int) -> Optional[str]:
    """Looks up the direct RSS feed URL for an iTunes collection ID."""
    try:
        url = "https://itunes.apple.com/lookup"
        params = {"id": collection_id}
        res = await client.get(url, params=params, timeout=settings.ITUNES_API_TIMEOUT_SECONDS)
        res.raise_for_status()
        data = res.json()
        results = data.get("results", [])
        if results and "feedUrl" in results[0]:
            return results[0]["feedUrl"]
    except Exception as e:
        logger.warning("Failed lookup for collectionId %s: %s", collection_id, e)
    return None


async def search_itunes(term: str, limit: int = 24, country: str = "us") -> List[ITunesSearchResult]:
    """
    Searches the Apple iTunes Search API for podcasts with concurrent feed resolution.
    """
    if not term or not term.strip():
        return []

    headers = {"User-Agent": f"PodcastHub/{settings.APP_VERSION}"}
    async with httpx.AsyncClient(timeout=settings.ITUNES_API_TIMEOUT_SECONDS, headers=headers) as client:
        try:
            url = "https://itunes.apple.com/search"
            params = {
                "media": "podcast",
                "term": term.strip(),
                "limit": limit,
                "country": country,
            }
            res = await client.get(url, params=params)
            res.raise_for_status()
            data = res.json()
            raw_results = data.get("results", [])
        except Exception as e:
            logger.error("Error searching iTunes for '%s': %s", term, e)
            raise RuntimeError(f"iTunes search failed: {e}") from e

        results: List[ITunesSearchResult] = []
        lookup_tasks = []
        lookup_indices = []

        for idx, item in enumerate(raw_results):
            cid = item.get("collectionId")
            feed_url = item.get("feedUrl")

            result_item = ITunesSearchResult(
                collectionId=cid,
                title=item.get("collectionName") or "Unknown Podcast",
                author=item.get("artistName") or "Unknown Author",
                image=item.get("artworkUrl600") or item.get("artworkUrl100"),
                website=item.get("collectionViewUrl"),
                feed_url=feed_url,
                exists=False,
            )
            results.append(result_item)

            if not feed_url and cid:
                lookup_tasks.append(lookup_itunes_feed(client, cid))
                lookup_indices.append(idx)

        # Concurrently resolve missing feeds
        if lookup_tasks:
            resolved_feeds = await asyncio.gather(*lookup_tasks, return_exceptions=True)
            for item_idx, feed_res in zip(lookup_indices, resolved_feeds):
                if isinstance(feed_res, str) and feed_res:
                    results[item_idx].feed_url = feed_res

        return results
