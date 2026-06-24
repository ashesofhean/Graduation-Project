"""混合检索引擎 - 向量检索 + BM25 + RRF融合 + Rerank"""

import re
import math
from collections import defaultdict
from app.core.embedding import embed_query
from app.repositories.vector_repo import VectorRepository


class BM25Scorer:
    """简易 BM25 关键词打分器"""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.doc_lengths: dict[str, int] = {}       # doc_id → 长度
        self.avg_dl: float = 0
        self.inverted_index: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))  # term → {doc_id: count}
        self.total_docs: int = 0

    def tokenize(self, text: str) -> list[str]:
        """中文简易分词：按2字滑动+单字"""
        text = re.sub(r'[^一-龥a-zA-Z0-9]', ' ', text.lower())
        tokens = []
        for word in re.findall(r'[一-龥]+', text):
            if len(word) == 1:
                tokens.append(word)
            else:
                tokens.extend([word[i:i+2] for i in range(len(word)-1)])
        tokens.extend(re.findall(r'[a-zA-Z0-9]+', text))
        return tokens

    def add_document(self, doc_id: str, content: str):
        tokens = self.tokenize(content)
        self.doc_lengths[doc_id] = len(tokens)
        for token in tokens:   # 遍历原始 tokens 列表，正确统计 TF
            self.inverted_index[token][doc_id] += 1
        self.total_docs += 1
        if self.total_docs > 0:
            self.avg_dl = sum(self.doc_lengths.values()) / self.total_docs

    def score(self, query: str, doc_id: str, content: str) -> float:
        """计算 BM25 分数"""
        tokens = self.tokenize(query)
        doc_len = self.doc_lengths.get(doc_id, 0)
        if doc_len == 0:
            return 0

        score = 0.0
        for token in set(tokens):
            df = len(self.inverted_index.get(token, {}))
            if df == 0:
                continue
            tf = self.inverted_index[token].get(doc_id, 0)
            idf = math.log((self.total_docs - df + 0.5) / (df + 0.5) + 1)
            numerator = tf * (self.k1 + 1)
            denominator = tf + self.k1 * (1 - self.b + self.b * doc_len / self.avg_dl)
            score += idf * numerator / denominator
        return score


def rrf_fusion(
    vector_results: list[dict],
    bm25_results: list[dict],
    k: int = 60,
    top_k: int = 20,
) -> list[dict]:
    """
    RRF (Reciprocal Rank Fusion) 融合策略
    对两路检索结果按排名加权融合
    """
    merged: dict[str, dict] = {}

    for rank, item in enumerate(vector_results):
        doc_id = item["chunk_id"]
        rrf_score = 1.0 / (k + rank + 1)
        if doc_id not in merged:
            merged[doc_id] = {**item, "rrf_score": rrf_score}
        else:
            merged[doc_id]["rrf_score"] += rrf_score

    for rank, item in enumerate(bm25_results):
        doc_id = item["chunk_id"]
        rrf_score = 1.0 / (k + rank + 1)
        if doc_id not in merged:
            merged[doc_id] = {**item, "rrf_score": rrf_score}
        else:
            merged[doc_id]["rrf_score"] += rrf_score

    results = sorted(merged.values(), key=lambda x: x.get("rrf_score", 0), reverse=True)
    return results[:top_k]


class HybridRetriever:
    """混合检索编排"""

    def __init__(self):
        self.vector_repo = VectorRepository()
        self.bm25: BM25Scorer | None = None

    def build_bm25_index(self, chunks: list[dict]):
        """构建 BM25 索引（从PG加载chunk列表）"""
        self.bm25 = BM25Scorer()
        for c in chunks:
            self.bm25.add_document(c["chunk_id"], c["content"])

    def retrieve(self, query: str, kb_id: str, top_k: int = 20) -> list[dict]:
        """
        执行混合检索：
        1. 查询向量化
        2. Milvus ANN 搜索
        3. BM25 关键词搜索（如果有索引）
        4. RRF 融合
        """
        # 查询向量化
        query_vector = embed_query(query)

        # 向量检索
        vector_results = self.vector_repo.search(query_vector, kb_id, top_k=top_k * 2)

        # BM25 关键词检索
        if self.bm25:
            bm25_results = []
            for c in self.bm25.doc_lengths:
                # 只算同一知识库的
                for vr in vector_results:
                    if vr["chunk_id"] == c:
                        content = vr["content"]
                        s = self.bm25.score(query, c, content)
                        bm25_results.append({**vr, "bm25_score": s})
                        break
            bm25_results.sort(key=lambda x: x.get("bm25_score", 0), reverse=True)
            bm25_results = bm25_results[:top_k * 2]
        else:
            bm25_results = []

        # RRF 融合
        if bm25_results:
            results = rrf_fusion(vector_results, bm25_results, top_k=top_k)
        else:
            results = vector_results[:top_k]

        return results
