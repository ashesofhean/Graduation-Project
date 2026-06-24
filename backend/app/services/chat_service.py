"""问答服务 - RAG 完整流程编排 + SSE 流式输出"""

from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.conversation import Conversation
from app.models.message import Message
from app.repositories.conv_repo import ConversationRepository
from app.repositories.kb_repo import KBRepository
from app.core.retriever import HybridRetriever
from app.core.reranker import rerank
from app.core.llm import generate_answer_stream
from app.core.embedding import embed_query
from app.repositories.vector_repo import VectorRepository
from app.utils.exceptions import NotFoundError, ForbiddenError


class ChatService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.conv_repo = ConversationRepository(db)
        self.kb_repo = KBRepository(db)

    async def get_or_create_conversation(self, user_id: str, kb_id: str,
                                          title: str = "新对话") -> Conversation:
        # 验证知识库存在
        kb = await self.kb_repo.get_by_id(kb_id)
        if not kb:
            raise NotFoundError("知识库不存在")

        conv = Conversation(
            user_id=user_id,
            kb_id=kb_id,
            title=title,
        )
        return await self.conv_repo.create(conv)

    async def get_conversation(self, conv_id: str, user_id: str) -> Conversation:
        conv = await self.conv_repo.get_by_id(conv_id)
        if not conv:
            raise NotFoundError("对话不存在")
        if conv.user_id != user_id:
            raise ForbiddenError("无权访问该对话")
        return conv

    async def list_conversations(self, user_id: str, page: int = 1, page_size: int = 20):
        return await self.conv_repo.list_by_user(user_id, page, page_size)

    async def delete_conversation(self, conv_id: str, user_id: str) -> None:
        conv = await self.get_conversation(conv_id, user_id)
        await self.conv_repo.delete(conv_id)

    async def get_messages(self, conv_id: str, user_id: str) -> list[dict]:
        """获取对话历史消息"""
        conv = await self.get_conversation(conv_id, user_id)
        messages = await self.conv_repo.get_messages(conv_id)
        return [{
            "id": m.id, "conv_id": m.conv_id, "role": m.role,
            "content": m.content, "sources": m.sources or [],
            "created_at": m.created_at.isoformat(),
        } for m in messages]

    async def chat_stream(
        self,
        conv_id: str,
        question: str,
        kb_id: str,
        user_id: str,
    ) -> AsyncGenerator[dict, None]:
        """
        RAG 问答流式处理主流程：
        1. 保存用户问题
        2. 获取对话历史
        3. 检索 + 重排序
        4. LLM 流式生成
        5. 保存 AI 回答
        """
        # 1. 保存用户消息
        user_msg = await self.conv_repo.save_message(Message(
            conv_id=conv_id, role="user", content=question,
        ))

        # 2. 获取对话历史（最近10条）
        history = await self.conv_repo.get_last_messages(conv_id, limit=10)
        chat_history = [
            {"role": m.role, "content": m.content}
            for m in history
            if m.id != user_msg.id  # 排除刚存进去的当前消息
        ]

        # 更新对话标题（取问题前30字）
        conv = await self.conv_repo.get_by_id(conv_id)
        if conv and conv.title == "新对话":
            conv.title = question[:30] + ("..." if len(question) > 30 else "")
            await self.conv_repo.update(conv)

        # 3. 混合检索（构建 BM25 索引 + 向量检索）
        retriever = HybridRetriever()
        # 从 PG 加载当前知识库的所有 chunks，构建 BM25 关键词索引
        from app.repositories.doc_repo import DocumentRepository
        from app.models.chunk import Chunk
        from sqlalchemy import select
        doc_repo = DocumentRepository(self.db)
        result = await self.db.execute(
            select(Chunk).where(Chunk.kb_id == kb_id)
        )
        db_chunks = result.scalars().all()
        if db_chunks:
            retriever.build_bm25_index([
                {"chunk_id": c.id, "content": c.content}
                for c in db_chunks
            ])

        try:
            retrieved = retriever.retrieve(question, kb_id, top_k=20)
        except Exception as e:
            yield {"type": "error", "message": f"检索失败: {str(e)}"}
            return

        if not retrieved:
            yield {"type": "error", "message": "未在知识库中找到相关内容，请尝试换个问法或检查知识库是否已上传文档。"}
            return

        # 4. Reranker 重排序
        reranked = rerank(question, retrieved, top_k=5)

        # 5. 构建 LLM 上下文
        context_chunks = [
            {
                "content": r.get("content", ""),
                "doc_name": r.get("metadata", {}).get("doc_name", "未知文档"),
                "page_number": r.get("metadata", {}).get("page_number", 0),
            }
            for r in reranked
        ]

        # 6. 流式生成答案
        full_answer = ""
        async for token in generate_answer_stream(question, context_chunks, chat_history):
            full_answer += token
            yield {"type": "token", "content": token}

        # 7. 构建引用来源
        sources = []
        for r in reranked:
            sources.append({
                "doc_name": r.get("metadata", {}).get("doc_name", "未知文档"),
                "page_number": r.get("metadata", {}).get("page_number", 0),
                "content_snippet": r.get("content", "")[:200],
                "score": round(r.get("rerank_score", r.get("score", 0)), 4),
            })

        # 8. 保存 AI 回答
        await self.conv_repo.save_message(Message(
            conv_id=conv_id,
            role="assistant",
            content=full_answer,
            sources=sources,
        ))

        # 9. 输出完成事件
        yield {"type": "done", "sources": sources}
