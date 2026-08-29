"""Schemas for X API payloads used inside the application."""

from datetime import datetime

from pydantic import BaseModel, Field


class XUser(BaseModel):
    id: str
    username: str
    name: str | None = None


class XPost(BaseModel):
    x_post_id: str
    text: str
    published_at: datetime
    username: str
    post_url: str | None = None


class CollectionRunSummary(BaseModel):
    sources_processed: int = 0
    posts_found: int = 0
    new_posts: int = 0
    relevant_posts: int = 0
    stock_analyses_created: int = 0
    failed: int = 0
    errors: list[str] = Field(default_factory=list)
