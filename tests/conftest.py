import pytest
import pytest_asyncio
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import SQLModel

from app.main import app
from app.core.database import get_session
from app.models.podcast import Podcast, Episode

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def test_session() -> AsyncGenerator[AsyncSession, None]:
    """Provides an isolated in-memory test database session."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False, future=True)
    
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

    session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with session_maker() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def client(test_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Test client overriding the get_session dependency with the in-memory test database."""
    async def _get_test_session():
        yield test_session

    app.dependency_overrides[get_session] = _get_test_session
    transport = ASGITransport(app=app)
    
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
def sample_rss_xml() -> str:
    """Mock XML RSS Feed fixture with 2 episodes."""
    return """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
      <channel>
        <title>Engineering Mindset Podcast</title>
        <link>https://example.com/podcast</link>
        <description>Deep dives into software engineering, architecture, and technology.</description>
        <itunes:image href="https://example.com/podcast-artwork.jpg"/>
        <item>
          <title>Episode 1: Scalable Async Microservices</title>
          <link>https://example.com/ep1</link>
          <guid>guid-001-microservices</guid>
          <pubDate>Mon, 15 Jan 2026 10:00:00 GMT</pubDate>
          <description>How to build non-blocking event-driven architectures with FastAPI.</description>
          <enclosure url="https://example.com/audio/ep1.mp3" length="34567890" type="audio/mpeg"/>
          <itunes:duration>45:20</itunes:duration>
        </item>
        <item>
          <title>Episode 2: Modern SQL & Concurrency</title>
          <link>https://example.com/ep2</link>
          <guid>guid-002-sql-concurrency</guid>
          <pubDate>Mon, 22 Jan 2026 10:00:00 GMT</pubDate>
          <description>Database optimizations, connection pooling, and ACID durability.</description>
          <enclosure url="https://example.com/audio/ep2.mp3" length="42123456" type="audio/mpeg"/>
          <itunes:duration>52:10</itunes:duration>
        </item>
      </channel>
    </rss>
    """
