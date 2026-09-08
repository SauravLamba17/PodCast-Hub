from datetime import datetime
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship, UniqueConstraint


class Podcast(SQLModel, table=True):
    __tablename__ = "podcasts"

    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(index=True)
    rss_url: str = Field(unique=True, index=True)
    link: Optional[str] = Field(default=None)
    image_url: Optional[str] = Field(default=None)
    description: Optional[str] = Field(default=None)
    etag: Optional[str] = Field(default=None)
    last_modified: Optional[str] = Field(default=None)
    last_refreshed: Optional[datetime] = Field(default_factory=datetime.utcnow)

    # Cascading relationship: deleting a podcast automatically deletes all child episodes
    episodes: List["Episode"] = Relationship(
        back_populates="podcast",
        sa_relationship_kwargs={"cascade": "all, delete-orphan", "lazy": "selectin"}
    )


class Episode(SQLModel, table=True):
    __tablename__ = "episodes"
    __table_args__ = (
        UniqueConstraint("podcast_id", "guid", name="uq_podcast_episode_guid"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    podcast_id: int = Field(foreign_key="podcasts.id", index=True)
    title: str = Field(index=True)
    audio_url: str
    link: Optional[str] = Field(default=None)
    description: Optional[str] = Field(default=None)
    published: Optional[datetime] = Field(default=None, index=True)
    duration: Optional[str] = Field(default=None)
    guid: Optional[str] = Field(default=None, index=True)

    podcast: Optional[Podcast] = Relationship(back_populates="episodes")
