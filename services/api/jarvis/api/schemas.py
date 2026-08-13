"""Pydantic request/response schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None
    profile_id: str | None = None
    use_tools: bool = True


class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    content: str
    tool_calls: list[dict] = Field(default_factory=list)
    memories_used: list[dict] = Field(default_factory=list)


class MemoryCreate(BaseModel):
    content: str
    importance: float = 0.5
    tags: list[str] = Field(default_factory=list)


class ProfileCreate(BaseModel):
    name: str
    preferences: dict[str, Any] = Field(default_factory=dict)


class ProfileUpdate(BaseModel):
    name: str | None = None
    is_active: bool | None = None
    preferences: dict[str, Any] | None = None


class SettingsPatch(BaseModel):
    settings: dict[str, Any]


class NoteCreate(BaseModel):
    title: str
    body: str = ""
    tags: list[str] = Field(default_factory=list)


class NoteUpdate(BaseModel):
    title: str | None = None
    body: str | None = None
    pinned: bool | None = None


class EventCreate(BaseModel):
    title: str
    start_at: datetime
    end_at: datetime | None = None
    description: str | None = None
    location: str | None = None
    reminder_minutes: int | None = None


class ReminderCreate(BaseModel):
    title: str
    due_at: datetime


class AppLaunch(BaseModel):
    name_or_path: str


class FileListRequest(BaseModel):
    path: str


class FileWriteRequest(BaseModel):
    path: str
    content: str


class BrowserNavigate(BaseModel):
    url: str


class PluginInvoke(BaseModel):
    action: str
    params: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
