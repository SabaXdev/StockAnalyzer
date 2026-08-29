"""Pydantic schemas for source endpoints."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SourceBase(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    display_name: str | None = Field(default=None, max_length=128)


class SourceCreate(SourceBase):
    x_user_id: str | None = Field(default=None, max_length=64)
    active: bool = True


class SourceUpdate(BaseModel):
    display_name: str | None = Field(default=None, max_length=128)
    x_user_id: str | None = Field(default=None, max_length=64)
    active: bool | None = None


class SourceRead(SourceBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    x_user_id: str | None
    active: bool
    created_at: datetime
    updated_at: datetime
