# RAG 智能知识问答系统

上传文档 → 提问 → AI 从文档中找答案 + 标注来源

---

## 快速启动（三步）

按顺序双击项目根目录下的三个文件：

```
① start_docker.bat    → 启动数据库（10秒）
② start_backend.bat   → 启动后端（40秒，首次需加载AI模型）
③ start_frontend.bat  → 启动前端（30秒）
```

然后浏览器打开：**http://localhost:3000**

---

## 使用流程

| 步骤 | 操作 |
|------|------|
| 1. 注册 | 打开网站 → 点「注册」→ 填用户名/邮箱/密码 |
| 2. 创建知识库 | 点「+ 创建知识库」→ 起个名字 |
| 3. 上传文档 | 点「管理文档」→ 拖入 PDF / Word / TXT 文件 |
| 4. 开始问答 | 点「开始问答」→ 输入问题 → AI 回答+引用来源 |

> 测试文件：`test_doc/学生手册.txt`

---

## 技术栈

```
前端：React 18 + Ant Design 5 + TypeScript
后端：Python FastAPI + SQLAlchemy + Celery
数据库：PostgreSQL (pgvector) + Milvus (向量) + MinIO (文件) + Redis (缓存)
AI：BGE-M3 (本地向量化) + BGE-Reranker (本地重排) + DeepSeek-Chat (云端生成)
```

---

## 系统架构

```
浏览器 :3000
    │
    ▼
Nginx :80
    │
    ├── /api/* → 后端 FastAPI :8000
    │               ├── PostgreSQL  ← 业务数据 + 文本块
    │               ├── Milvus      ← 向量（语义搜索）
    │               ├── MinIO       ← 原始文件
    │               └── Redis       ← 缓存 + 任务队列
    │
    └── /* → 前端静态文件
```

---

## RAG 工作流程

### 文档入库
```
PDF/Word/TXT → 解析文字 → 清洗 → 切成500字小块
→ BGE-M3 向量化 → 同时存入 Milvus + PostgreSQL
```

### 智能问答
```
你的问题 → 向量化 → 两路搜索（语义 + 关键词）→ 融合 Top20
→ 重排序 Top5 → 拼成提示词 → DeepSeek 流式生成 → 返回答案+来源
```

---

## 项目结构

```
├── backend/           Python 后端
│   ├── app/
│   │   ├── api/       接口路由
│   │   ├── core/      AI 模型调用、检索算法
│   │   ├── pipeline/  文档解析分块入库
│   │   ├── models/    ORM 数据库模型
│   │   └── services/  业务逻辑
│   └── .env           配置文件
├── frontend/          React 前端
├── models/            AI 模型文件 (BGE-M3, BGE-Reranker, 各约2GB)
├── test_doc/          测试文档
└── docker-compose.yml Docker 编排
```

---

## 配置 (.env)

```env
# 数据库
DATABASE_URL=postgresql+asyncpg://rag_user:rag_password@localhost:5432/rag_knowledge
MILVUS_HOST=localhost
MINIO_ENDPOINT=localhost:9000

# LLM（可换 OpenAI）
OPENAI_API_KEY=sk-xxxx
OPENAI_MODEL=deepseek-chat
OPENAI_BASE_URL=https://api.deepseek.com/v1

# 分块参数
CHUNK_SIZE=500
CHUNK_OVERLAP=50
```

---

## 默认端口

| 端口 | 服务 | 用途 |
|------|------|------|
| 3000 | 前端 | 浏览器访问 |
| 8000 | 后端 | API 接口 |
| 5432 | PostgreSQL | 业务数据库 |
| 19530 | Milvus | 向量检索 |
| 9000 | MinIO | 文件存储 |
| 6379 | Redis | 缓存队列 |

---

## 常见问题

**打不开页面？**
→ 检查三个 bat 文件是否都执行了，Docker 是否在运行

**上传失败？**
→ 检查 Docker 服务状态，文件是否超过 50MB，格式是否支持

**问答没反应？**
→ 检查 `.env` 里的 API Key 是否正确

**怎么重置？**
```bash
docker compose down -v
docker compose up -d
```
