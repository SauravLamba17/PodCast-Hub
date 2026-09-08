from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, HttpUrl, ConfigDict


class EpisodeBase(BaseModel):
    title: str
    audio_url: str
    link: Optional[str] = None
    description: Optional[str] = None
    published: Optional[datetime] = None
    duration: Optional[str] = None
    guid: Optional[str] = None


class EpisodeRead(EpisodeBase):
    id: int
    podcast_id: int

    model_config = ConfigDict(from_attributes=True)


class PodcastBase(BaseModel):
    title: str
    rss_url: str
    link: Optional[str] = None
    image_url: Optional[str] = None
    description: Optional[str] = None


class PodcastCreate(BaseModel):
    rss_url: str


class PodcastRead(PodcastBase):
    id: int
    last_refreshed: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class PodcastDetailRead(PodcastRead):
    episodes: List[EpisodeRead] = []

    model_config = ConfigDict(from_attributes=True)


class ITunesSearchResult(BaseModel):
    collectionId: Optional[int] = None
    title: Optional[str] = None
    author: Optional[str] = None
    image: Optional[str] = None
    website: Optional[str] = None
    feed_url: Optional[str] = None
    exists: bool = False


class FeedIngestResult(BaseModel):
    podcast: PodcastRead
    new_episodes_count: int
    status: str


class HealthResponse(BaseModel):
    status: str = "healthy"
    version: str = "2.0.0"
    database: str = "connected"
