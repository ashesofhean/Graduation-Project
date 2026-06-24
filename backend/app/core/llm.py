"""LLM 调用封装 - 支持 OpenAI / 本地模型 + 流式输出"""

from typing import AsyncGenerator
from openai import AsyncOpenAI
from app.config import get_settings


def get_client() -> AsyncOpenAI:
    settings = get_settings()
    return AsyncOpenAI(
        api_key=settings.OPENAI_API_KEY,
        base_url=settings.OPENAI_BASE_URL,
    )


RAG_SYSTEM_PROMPT = """你是一个专业的知识问答助手。请根据提供的参考资料回答用户问题。

规则：
1. 只基于参考资料回答，不要编造信息
2. 如果参考资料不足以回答问题，请诚实说明"根据现有资料无法确定"
3. 回答时请引用具体的来源（标注文档名称和页码）
4. 回答要条理清晰、简洁易懂
5. 如果问题与参考资料无关，请引导用户提出相关问题"""


async def generate_answer_stream(
    question: str,
    context_chunks: list[dict],
    chat_history: list[dict] | None = None,
    model: str | None = None,
) -> AsyncGenerator[str, None]:
    """
    流式生成答案
    - question: 用户问题
    - context_chunks: [{"content": "...", "doc_name": "...", "page_number": 0}, ...]
    - chat_history: [{"role": "user/assistant", "content": "..."}, ...]
    - yield: 逐 token 字符串
    """
    settings = get_settings()
    client = get_client()
    model = model or settings.OPENAI_MODEL

    # 拼接上下文
    context_text = "\n\n---\n".join([
        f"[来源: {c.get('doc_name', '未知')}, 页码: {c.get('page_number', '-')}]\n{c.get('content', '')}"
        for c in context_chunks
    ])

    # 构建消息列表
    messages = [{"role": "system", "content": RAG_SYSTEM_PROMPT}]

    # 插入历史对话
    if chat_history:
        messages.extend(chat_history)

    # 当前问答
    messages.append({
        "role": "user",
        "content": f"参考资料：\n\n{context_text}\n\n用户问题：{question}\n\n请基于以上参考资料回答问题。"
    })

    # 流式调用
    stream = await client.chat.completions.create(
        model=model,
        messages=messages,
        stream=True,
        temperature=0.3,
        max_tokens=2048,
    )

    async for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content
