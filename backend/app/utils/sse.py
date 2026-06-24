"""SSE (Server-Sent Events) 流式输出工具"""

import json
from typing import AsyncGenerator, Optional


def sse_event(event: str, data: dict) -> str:
    """格式化为 SSE 协议字符串"""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def sse_token(token: str) -> str:
    """逐字输出事件"""
    return sse_event("token", {"content": token})


def sse_done(sources: Optional[list] = None) -> str:
    """输出完成事件"""
    return sse_event("done", {"sources": sources or []})


def sse_error(message: str) -> str:
    """输出错误事件"""
    return sse_event("error", {"message": message})
