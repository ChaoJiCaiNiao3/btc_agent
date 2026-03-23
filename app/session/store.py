from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any


class SessionStore:
    """
    内存对话历史存储。
    生产环境可替换为 Redis 实现，接口保持不变。
    """

    def __init__(self) -> None:
        self._sessions: dict[str, dict] = {}

    def create(self) -> str:
        session_id = str(uuid.uuid4())
        self._sessions[session_id] = {
            "messages": [],
            "created_at": datetime.now(UTC).isoformat(),
            "updated_at": datetime.now(UTC).isoformat(),
        }
        return session_id

    def get_or_create(self, session_id: str | None) -> tuple[str, list[dict]]:
        """返回 (session_id, messages)，若 session_id 不存在则新建。"""
        if session_id and session_id in self._sessions:
            return session_id, self._sessions[session_id]["messages"]
        new_id = self.create()
        return new_id, []

    def save(self, session_id: str, messages: list[dict[str, Any]]) -> None:
        if session_id not in self._sessions:
            self._sessions[session_id] = {
                "created_at": datetime.now(UTC).isoformat(),
            }
        self._sessions[session_id]["messages"] = messages
        self._sessions[session_id]["updated_at"] = datetime.now(UTC).isoformat()

    def get(self, session_id: str) -> dict | None:
        return self._sessions.get(session_id)

    def delete(self, session_id: str) -> bool:
        if session_id in self._sessions:
            del self._sessions[session_id]
            return True
        return False

    def list_ids(self) -> list[str]:
        return list(self._sessions.keys())


# 全局单例
store = SessionStore()
