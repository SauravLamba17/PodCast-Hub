import pytest
import feedparser
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession
from app.models.podcast import Podcast, Episode
from app.services.rss_ingestion import ingest_feed_entries, _extract_audio_url, _parse_published_date


@pytest.mark.asyncio
async def test_rss_feed_ingestion_and_deduplication(test_session: AsyncSession, sample_rss_xml: str):
    """Tests that RSS XML entries are properly ingested and duplicates are prevented."""
    # 1. Setup podcast
    podcast = Podcast(
        title="Engineering Mindset Podcast",
        rss_url="https://example.com/feed.xml",
    )
    test_session.add(podcast)
    await test_session.commit()
    await test_session.refresh(podcast)

    # 2. Parse sample XML feed
    feed = feedparser.parse(sample_rss_xml)
    assert len(feed.entries) == 2

    # 3. Ingest first time
    count = await ingest_feed_entries(feed, podcast, test_session)
    assert count == 2

    # Verify DB has 2 episodes
    stmt = select(Episode).where(Episode.podcast_id == podcast.id)
    episodes = (await test_session.exec(stmt)).all()
    assert len(episodes) == 2
    assert episodes[0].guid in ["guid-001-microservices", "guid-002-sql-concurrency"]

    # 4. Ingest second time with same feed (deduplication check)
    second_count = await ingest_feed_entries(feed, podcast, test_session)
    assert second_count == 0  # 0 new episodes added

    # Verify count remains 2
    episodes_after = (await test_session.exec(stmt)).all()
    assert len(episodes_after) == 2


def test_audio_url_extraction(sample_rss_xml: str):
    """Verifies enclosure audio extraction."""
    feed = feedparser.parse(sample_rss_xml)
    audio_url = _extract_audio_url(feed.entries[0])
    assert audio_url == "https://example.com/audio/ep1.mp3"


def test_date_parsing(sample_rss_xml: str):
    """Verifies RFC-822 date parsing."""
    feed = feedparser.parse(sample_rss_xml)
    pub_date = _parse_published_date(feed.entries[0])
    assert pub_date is not None
    assert pub_date.year == 2026
    assert pub_date.month == 1
    assert pub_date.day == 15
