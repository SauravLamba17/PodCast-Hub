import pytest
from httpx import AsyncClient
from sqlmodel.ext.asyncio.session import AsyncSession
from app.models.podcast import Podcast, Episode


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    """Verifies that the /api/v1/health endpoint reports healthy status."""
    res = await client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"
    assert "version" in data


@pytest.mark.asyncio
async def test_landing_page_render(client: AsyncClient):
    """Verifies that the 3D dynamic landing page renders successfully."""
    res = await client.get("/")
    assert res.status_code == 200
    assert "Your Universe of Sound" in res.text
    assert "canvas-3d-container" in res.text


@pytest.mark.asyncio
async def test_empty_library_view(client: AsyncClient):
    """Verifies the empty library state."""
    res = await client.get("/library")
    assert res.status_code == 200
    assert "Your Library is Empty" in res.text


@pytest.mark.asyncio
async def test_podcast_crud_and_cascade(test_session: AsyncSession, client: AsyncClient):
    """Tests podcast creation, episode association, and cascade delete."""
    # 1. Seed podcast and episode
    podcast = Podcast(
        title="Test Tech Show",
        rss_url="https://test.example.com/feed.xml",
        description="A great tech podcast",
    )
    test_session.add(podcast)
    await test_session.commit()
    await test_session.refresh(podcast)

    ep1 = Episode(
        podcast_id=podcast.id,
        title="Test Episode 1",
        audio_url="https://test.example.com/audio1.mp3",
        guid="test-guid-1",
    )
    ep2 = Episode(
        podcast_id=podcast.id,
        title="Test Episode 2",
        audio_url="https://test.example.com/audio2.mp3",
        guid="test-guid-2",
    )
    test_session.add_all([ep1, ep2])
    await test_session.commit()

    # 2. Test API list
    res = await client.get("/api/v1/podcasts")
    assert res.status_code == 200
    podcasts_data = res.json()
    assert len(podcasts_data) == 1
    assert podcasts_data[0]["title"] == "Test Tech Show"

    # 3. Test Podcast Detail with Episodes
    res = await client.get(f"/api/v1/podcasts/{podcast.id}")
    assert res.status_code == 200
    detail_data = res.json()
    assert len(detail_data["episodes"]) == 2

    # 4. Test Search
    res = await client.get("/api/v1/episodes/search?q=Episode 1")
    assert res.status_code == 200
    search_data = res.json()
    assert len(search_data) == 1
    assert search_data[0]["title"] == "Test Episode 1"

    # 5. Delete Podcast and Verify Cascade Delete of Episodes
    del_res = await client.delete(f"/api/v1/podcasts/{podcast.id}")
    assert del_res.status_code == 204

    # Verify episodes are gone
    ep_check = await client.get(f"/api/v1/episodes/{ep1.id}")
    assert ep_check.status_code == 404
