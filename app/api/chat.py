from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.agent import loop as agent_loop
from app.schemas import ChatRequest, DeleteResponse, SessionInfo
from app.session.store import store

router = APIRouter(prefix="/chat", tags=["chat"])


# ── POST /chat ─────────────────────────────────────────────────────────────────

@router.post("", summary="发送消息（SSE 流式响应）")
async def chat(req: ChatRequest) -> StreamingResponse:
    session_id, history = store.get_or_create(req.session_id)

    async def event_stream():
        # 首先告知客户端本次使用的 session_id
        yield _sse({"type": "session", "session_id": session_id})

        collected_text = ""

        async for event in agent_loop.run(history, req.message):
            yield _sse(event)

            if event["type"] == "text":
                collected_text += event["content"]

            if event["type"] == "done":
                # 保存对话历史
                new_history = agent_loop.updated_history(
                    history, req.message, collected_text
                )
                store.save(session_id, new_history)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


# ── GET /chat/sessions/{session_id} ────────────────────────────────────────────

@router.get("/sessions/{session_id}", response_model=SessionInfo, summary="获取会话历史")
async def get_session(session_id: str) -> SessionInfo:
    data = store.get(session_id)
    if data is None:
        raise HTTPException(status_code=404, detail="session not found")
    return SessionInfo(
        session_id=session_id,
        messages=data["messages"],
        created_at=data.get("created_at", ""),
        updated_at=data.get("updated_at", ""),
    )


# ── DELETE /chat/sessions/{session_id} ─────────────────────────────────────────

@router.delete("/sessions/{session_id}", response_model=DeleteResponse, summary="删除会话")
async def delete_session(session_id: str) -> DeleteResponse:
    ok = store.delete(session_id)
    if not ok:
        raise HTTPException(status_code=404, detail="session not found")
    return DeleteResponse(ok=True, session_id=session_id)


# ── GET /chat/sessions ──────────────────────────────────────────────────────────

@router.get("/sessions", summary="列出所有会话 ID")
async def list_sessions() -> dict:
    return {"session_ids": store.list_ids()}


# ── helpers ────────────────────────────────────────────────────────────────────

def _sse(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
