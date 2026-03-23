from __future__ import annotations

from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.chat import router as chat_router

app = FastAPI(
    title="BTC Low-Vol Direction Agent",
    description="可对话的 BTC 低波突破方向量化分析 Agent，基于 Anthropic tool use + ReAct loop。",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)


@app.get("/health", tags=["system"])
async def health() -> dict:
    return {"ok": True, "as_of": datetime.now(UTC).isoformat()}
