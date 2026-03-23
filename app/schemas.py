from __future__ import annotations

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., description="用户消息")
    session_id: str | None = Field(None, description="会话 ID，不传则新建")


class SessionInfo(BaseModel):
    session_id: str
    messages: list[dict]
    created_at: str
    updated_at: str


class DeleteResponse(BaseModel):
    ok: bool
    session_id: str
