from __future__ import annotations

import json
import os
from collections.abc import AsyncGenerator
from typing import Any

import anthropic

from app.agent.system_prompt import SYSTEM_PROMPT
from app.agent.tools.registry import TOOLS, dispatch

MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")
MAX_TOKENS = 8096
MAX_ITERATIONS = 10  # 防止无限循环

_client = anthropic.AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


async def run(
    history: list[dict],
    user_message: str,
) -> AsyncGenerator[dict[str, Any], None]:
    """
    Agent ReAct loop。

    接收对话历史与新消息，以 async generator 方式逐步 yield SSE 事件：
      {"type": "text",      "content": "..."}          # 文本流
      {"type": "tool_call", "name": "...", "status": "calling" | "done"}
      {"type": "error",     "content": "..."}
      {"type": "done"}
    """
    history = [*history, {"role": "user", "content": user_message}]

    for iteration in range(MAX_ITERATIONS):
        # ── 流式调用 Claude ────────────────────────────────────────────────
        full_text = ""
        response_content: list[Any] = []

        async with _client.messages.stream(
            model=MODEL,
            system=SYSTEM_PROMPT,
            messages=history,
            tools=TOOLS,
            max_tokens=MAX_TOKENS,
        ) as stream:
            async for event in stream:
                # 实时流出文本 delta
                if (
                    event.type == "content_block_delta"
                    and event.delta.type == "text_delta"
                ):
                    chunk = event.delta.text
                    full_text += chunk
                    yield {"type": "text", "content": chunk}

            final = await stream.get_final_message()

        response_content = final.content
        stop_reason = final.stop_reason

        # 把本轮 assistant 回复追加到历史
        history.append({"role": "assistant", "content": response_content})

        # ── 推理结束 ───────────────────────────────────────────────────────
        if stop_reason == "end_turn":
            yield {"type": "done"}
            return

        # ── 需要调用工具 ───────────────────────────────────────────────────
        if stop_reason == "tool_use":
            tool_results = []

            for block in response_content:
                if block.type != "tool_use":
                    continue

                yield {"type": "tool_call", "name": block.name, "status": "calling"}

                result_str = await dispatch(block.name, block.input)

                yield {"type": "tool_call", "name": block.name, "status": "done"}

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result_str,
                })

            # 把工具结果作为 user 消息追加，继续下一轮
            history.append({"role": "user", "content": tool_results})
            continue

        # 其他 stop_reason（max_tokens 等）
        yield {"type": "error", "content": f"unexpected stop_reason: {stop_reason}"}
        yield {"type": "done"}
        return

    # 超出最大迭代次数
    yield {"type": "error", "content": "agent loop exceeded max iterations"}
    yield {"type": "done"}


def updated_history(
    history: list[dict],
    user_message: str,
    assistant_text: str,
) -> list[dict]:
    """返回追加了本轮对话的新历史（用于持久化）。"""
    return [
        *history,
        {"role": "user", "content": user_message},
        {"role": "assistant", "content": assistant_text},
    ]
