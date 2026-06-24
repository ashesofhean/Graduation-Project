# RAG 智能知识问答系统 — 完整说明文档

---

## 目录

1. [这个项目是什么](#1-这个项目是什么)
2. [系统工作原理](#2-系统工作原理)
3. [电脑上需要安装什么](#3-电脑上需要安装什么)
4. [项目文件结构](#4-项目文件结构)
5. [数据库表结构](#5-数据库表结构)
6. [后端每个模块的详细说明](#6-后端每个模块的详细说明)
7. [前端每个页面的详细说明](#7-前端每个页面的详细说明)
8. [API 接口完整列表](#8-api-接口完整列表)
9. [启动方式（三步）](#9-启动方式三步)
10. [使用教程](#10-使用教程)
11. [配置说明](#11-配置说明)
12. [常见问题排查](#12-常见问题排查)

---

## 1. 这个项目是什么

这是一个**基于 RAG（检索增强生成）的智能知识问答系统**。

通俗来说：
- 你上传一些文档（PDF、Word、Markdown、TXT）到系统里
- 系统会把文档内容拆碎、存起来
- 然后你可以像聊天一样问问题
- 系统会从你上传的文档里找到相关内容，交给 AI 生成带引用的答案

就像一个「能读你文档的 ChatGPT」。所有数据都在你自己的电脑上处理，不需要联网也能跑（除了最后一步调用 AI 生成回答）。

### 核心能力

| 功能 | 说明 |
|------|------|
| 📄 **文档管理** | 支持 PDF、Word、Markdown、TXT 四种格式 |
| 🔍 **混合检索** | 向量语义搜索 + BM25 关键词搜索，两路融合 |
| 🎯 **智能重排序** | 用专门的模型对检索结果重新打分排序 |
| 💬 **流式问答** | 打字机效果输出，不用等 |
| 📎 **来源引用** | 每个回答都会标注来自哪个文档、第几页 |
| 🔐 **用户认证** | 注册/登录，每人只能看自己的知识库 |

---

## 2. 系统工作原理

整个系统的处理流程分两大块：**文档入库** 和 **问答检索**。

### 📥 文档入库流程

```
你上传一个 PDF 文件
        │
        ▼
  ① 存入 MinIO（文件存储）
        │
        ▼
  ② 解析文档 → 提取纯文本
     PDF → PyMuPDF
     Word → python-docx
     Markdown → 转 HTML 再提取文字
     TXT → 直接读
        │
        ▼
  ③ 清洗文本 → 去掉多余空格、乱码
        │
        ▼
  ④ 分块 → 把长文档切成 500 字一块（有 50 字重叠）
        │
        ▼
  ⑤ 向量化 → BGE-M3 模型把每块变成 1024 维数字向量
        │
        ▼
  ⑥ 同时存入两个地方：
     ├── Milvus（向量数据库）  →  存向量，用来语义搜索
     └── PostgreSQL（关系数据库）→  存文本，用来关键词搜索
```

### 💬 问答检索流程

```
你输入一个问题："奖学金有几个等级？"
        │
        ▼
  ① 把问题也变成向量（用 BGE-M3）
        │
        ▼
  ② 两路同时搜索：
     ├── Milvus 向量搜索 → 找语义相近的文档片段（top 40）
     └── PostgreSQL BM25 → 找关键词匹配的文档片段（top 40）
        │
        ▼
  ③ RRF 融合算法 → 把两路结果合并，排 top 20
        │
        ▼
  ④ BGE-Reranker 重排序 → 用更精准的模型再排一遍，取 top 5
        │
        ▼
  ⑤ 拼接上下文 → 把 5 个最相关的片段 + 对话历史拼成提示词
        │
        ▼
  ⑥ DeepSeek 大模型 → 流式生成回答（打字机效果）
        │
        ▼
  ⑦ 返回给前端 + 附上引用来源
```

### 用到的 AI 模型

| 模型 | 作用 | 大小 | 运行位置 |
|------|------|------|----------|
| **BAAI/bge-m3** | 把文字变成向量 | 约 2.1 GB | 你的电脑 |
| **BAAI/bge-reranker-v2-m3** | 对搜索结果重新排序 | 约 2.1 GB | 你的电脑 |
| **DeepSeek-Chat** | 生成最终回答 | 云端 | DeepSeek 服务器 |

> 前两个模型存在 `models/` 目录里，第一次运行会自动加载。

---

## 3. 电脑上需要安装什么

### 必需软件

| 软件 | 版本 | 作用 |
|------|------|------|
| **Docker Desktop** | 最新版即可 | 运行数据库等基础设施 |
| **Python** | 3.11+ | 运行后端（装在 `D:\sofa\python\`） |
| **Node.js** | 20.x+ | 运行前端（装在 `D:\tool\node.js\`） |

### 基础设施（Docker 启动后自动提供）

| 服务 | 端口 | 账号 | 密码 | 作用 |
|------|------|------|------|------|
| PostgreSQL | 5432 | `rag_user` | `rag_password` | 业务数据库 |
| Milvus | 19530 | — | — | 向量检索 |
| MinIO | 9000 | `minioadmin` | `minioadmin` | 文件存储 |
| Redis | 6379 | — | — | 缓存+消息队列 |
| etcd | 2379 | — | — | Milvus 元数据 |

---

## 4. 项目文件结构

```
D:\Graduation Project\
│
├── start_docker.bat       ← 双击启动 Docker 服务
├── start_backend.bat      ← 双击启动后端
├── start_frontend.bat     ← 双击启动前端
│
├── backend/               ← Python FastAPI 后端
│   ├── .env               ← 环境配置（数据库密码、API Key 等）
│   ├── requirements.txt   ← Python 依赖列表
│   ├── Dockerfile         ← 后端容器化配置
│   └── app/
│       ├── main.py        ← 程序入口
│       ├── config.py      ← 配置管理（读取 .env）
│       ├── database.py    ← 数据库连接
│       │
│       ├── api/           ← API 路由层
│       │   └── v1/
│       │       ├── auth.py            ← 注册/登录
│       │       ├── knowledge_bases.py ← 知识库 CRUD
│       │       ├── documents.py       ← 文档上传/删除
│       │       ├── conversations.py   ← 对话管理
│       │       └── chat.py            ← 问答 SSE 流式接口
│       │
│       ├── core/          ← 核心算法
│       │   ├── llm.py             ← 大模型调用（DeepSeek）
│       │   ├── embedding.py       ← 向量化引擎（BGE-M3）
│       │   ├── reranker.py        ← 重排序器
│       │   └── retriever.py       ← 混合检索（向量+BM25+RRF融合）
│       │
│       ├── models/        ← 数据库 ORM 模型
│       │   ├── base.py            ← 基类（UUID、时间戳）
│       │   ├── user.py            ← 用户表
│       │   ├── knowledge_base.py  ← 知识库表
│       │   ├── document.py        ← 文档表
│       │   ├── chunk.py           ← 文本块表
│       │   ├── conversation.py    ← 对话表
│       │   ├── message.py         ← 消息表
│       │   └── feedback.py        ← 用户反馈表
│       │
│       ├── pipeline/     ← 文档处理流水线
│       │   ├── parser.py      ← 解析（PDF/Word/MD/TXT）
│       │   ├── cleaner.py     ← 清洗
│       │   ├── splitter.py    ← 分块
│       │   └── ingester.py    ← 总装（解析→清洗→分块→向量化→入库）
│       │
│       ├── repositories/ ← 数据访问层
│       │   ├── user_repo.py   ← 用户操作
│       │   ├── kb_repo.py     ← 知识库操作
│       │   ├── doc_repo.py    ← 文档操作
│       │   ├── conv_repo.py   ← 对话操作
│       │   ├── file_repo.py   ← MinIO 文件操作
│       │   ├── vector_repo.py ← Milvus 向量操作
│       │   └── cache_repo.py  ← Redis 缓存操作
│       │
│       ├── services/     ← 业务逻辑层
│       │   ├── auth_service.py   ← 认证（注册/登录/密码哈希）
│       │   ├── kb_service.py     ← 知识库管理
│       │   ├── doc_service.py    ← 文档管理
│       │   └── chat_service.py   ← 问答编排（RAG 全流程）
│       │
│       ├── schemas/      ← 请求/响应数据模型
│       └── utils/        ← 工具（JWT、SSE、异常处理）
│
├── frontend/             ← React TypeScript 前端
│   ├── package.json      ← 依赖和 NPM 脚本
│   └── src/
│       ├── App.tsx       ← 路由配置
│       ├── index.tsx     ← 入口
│       ├── services/
│       │   └── api.ts    ← 所有 API 调用封装
│       └── pages/
│           ├── LoginPage.tsx   ← 登录/注册页面
│           ├── KBListPage.tsx  ← 知识库管理页面
│           └── ChatPage.tsx    ← 问答聊天页面
│
├── models/               ← AI 模型文件（约 4.2 GB）
│   └── BAAI/
│       ├── bge-m3/               ← 向量化模型
│       └── bge-reranker-v2-m3/   ← 重排序模型
│
├── test_doc/             ← 测试文档
│   └── 学生手册.txt
│
├── docker-compose.yml    ← Docker 服务编排
└── nginx.conf            ← Nginx 反向代理配置（生产用）
```

---

## 5. 数据库表结构

系统使用 PostgreSQL，共有 8 张表：

### 5.1 `users` — 用户表

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | 字符串(32) | 主键，UUID |
| `username` | 字符串(64) | 用户名，唯一，不能重复 |
| `email` | 字符串(128) | 邮箱，唯一 |
| `password_hash` | 字符串(256) | 密码哈希（SHA256+随机盐） |
| `is_active` | 布尔 | 是否激活，默认 true |
| `role` | 字符串(16) | 角色：user 或 admin |
| `created_at` | 时间戳 | 创建时间 |
| `updated_at` | 时间戳 | 更新时间 |

### 5.2 `knowledge_bases` — 知识库表

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | 字符串(32) | 主键 |
| `name` | 字符串(128) | 知识库名称 |
| `description` | 长文本 | 描述 |
| `owner_id` | 字符串(32) | 所有者，外键关联 users |
| `chunk_size` | 整数 | 分块大小，默认 500 字 |
| `chunk_overlap` | 整数 | 分块重叠，默认 50 字 |
| `embedding_model` | 字符串(128) | 使用的向量模型 |

### 5.3 `documents` — 文档表

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | 字符串(32) | 主键 |
| `kb_id` | 字符串(32) | 所属知识库 |
| `filename` | 字符串(256) | 原始文件名 |
| `file_type` | 字符串(16) | 文件类型：pdf/docx/md/txt |
| `file_size` | 整数 | 文件大小（字节） |
| `minio_path` | 字符串(512) | 在 MinIO 中的存储路径 |
| `status` | 字符串(16) | 状态：pending/parsing/done/failed |
| `error_message` | 长文本 | 失败原因 |
| `chunk_count` | 整数 | 分块数量 |

### 5.4 `chunks` — 文本块表

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | 字符串(32) | 主键 |
| `doc_id` | 字符串(32) | 所属文档 |
| `kb_id` | 字符串(32) | 所属知识库 |
| `content` | 长文本 | 块内容 |
| `chunk_index` | 整数 | 在文档中的序号 |
| `page_number` | 整数 | 原始页码 |
| `vector_id` | 字符串(32) | Milvus 中的向量 ID |
| `metadata_` | JSON | 额外元数据 |

### 5.5 `conversations` — 对话表

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | 字符串(32) | 主键 |
| `user_id` | 字符串(32) | 所属用户 |
| `kb_id` | 字符串(32) | 关联知识库 |
| `title` | 字符串(256) | 对话标题 |

### 5.6 `messages` — 消息表

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | 字符串(32) | 主键 |
| `conv_id` | 字符串(32) | 所属对话 |
| `role` | 字符串(16) | 角色：user / assistant |
| `content` | 长文本 | 消息内容 |
| `sources` | JSON | 引用来源列表 |

### 5.7 `user_feedback` — 用户反馈表

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | 字符串(32) | 主键 |
| `message_id` | 字符串(32) | 被评价的消息 |
| `rating` | 整数 | 1=赞，-1=踩 |
| `comment` | 长文本 | 评论 |

---

## 6. 后端每个模块的详细说明

### 6.1 `app/main.py` — 程序入口

- 创建 FastAPI 应用，标题"RAG Knowledge Q&A System"
- 启动时自动创建数据库表
- 配置 CORS 跨域（允许 `localhost:3000`）
- 注册全局异常处理器
- 提供 `/api/health` 健康检查接口
- 加载 5 个路由模块

### 6.2 `app/config.py` — 配置管理

- 使用 `pydantic-settings`，自动从 `.env` 文件读取
- 所有配置项都有默认值，`.env` 文件可以覆盖

**关键默认值：**

| 配置 | 默认值 | 含义 |
|------|--------|------|
| `CHUNK_SIZE` | 500 | 每个文本块 500 字 |
| `CHUNK_OVERLAP` | 50 | 块之间重叠 50 字 |
| `MAX_UPLOAD_SIZE_MB` | 50 | 最大上传 50MB |
| `MILVUS_DIMENSION` | 1024 | 向量维度（BGE-M3 是 1024） |
| `RETRIEVAL_TOP_K` | 20 | 检索返回 top-20 |
| `RERANK_TOP_K` | 5 | 重排序后取 top-5 |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | 1440 | Token 有效期 24 小时 |

### 6.3 `app/database.py` — 数据库连接

- 使用 SQLAlchemy 2.0 异步引擎
- 连接池：最少 20 个连接，最多再溢出 10 个
- 开启 `pool_pre_ping`（每次使用前检查连接是否还活着）
- `get_db()` 函数为每个请求提供一个数据库会话，请求结束时自动提交

### 6.4 `app/core/embedding.py` — 向量化引擎

- 加载本地模型 `models/BAAI/bge-m3`
- 如果没有本地模型，自动从 HuggingFace 下载
- 模型用 `@lru_cache` 缓存，只加载一次
- `embed_texts()` 批量向量化，`embed_query()` 单条向量化
- 所有向量都做了归一化（`normalize_embeddings=True`）
- 输出维度：1024

### 6.5 `app/core/reranker.py` — 重排序器

- 加载本地模型 `models/BAAI/bge-reranker-v2-m3`
- 使用 `sentence_transformers.CrossEncoder`
- `rerank(query, candidates, top_k=5)` 
- 把每个候选文档和问题组成一对，模型打分
- 按分数从高到低排序，返回 top-K 个

### 6.6 `app/core/retriever.py` — 混合检索

这是整个系统的核心，实现了三路融合：

**① BM25Scorer 类** — 关键词打分器
- 对中文做简易分词（2字滑动窗口 + 单字）
- 对英文按单词分词
- 实现标准 BM25 算法（k1=1.5, b=0.75）
- 计算 IDF（逆文档频率）和 TF（词频）

**② rrf_fusion 函数** — RRF 融合算法
- 把向量检索结果和 BM25 结果合并
- 公式：`RRF_score = 1/(k + rank)`，两边分数相加
- 按 RRF 分数排序取 top-K

**③ HybridRetriever 类** — 编排器
- `build_bm25_index(chunks)` — 从 PostgreSQL 加载所有 chunk，构建 BM25 索引
- `retrieve(query, kb_id, top_k)` — 执行完整检索：
  1. 问题向量化
  2. Milvus ANN 搜索
  3. BM25 关键词搜索（如果有索引）
  4. RRF 融合

### 6.7 `app/core/llm.py` — 大模型调用

- 使用 OpenAI 兼容接口
- 实际指向 DeepSeek（`https://api.deepseek.com/v1`）
- 模型：`deepseek-chat`
- 系统提示词规定了：
  - 只基于参考资料回答
  - 信息不足时诚实说明
  - 引用具体来源（文档名+页码）
- 生成参数：`temperature=0.3`（低温度=更稳定），`max_tokens=2048`
- 流式生成：逐 token 返回

### 6.8 `app/pipeline/parser.py` — 文档解析

| 文件类型 | 使用的库 | 处理方式 |
|----------|----------|----------|
| PDF | PyMuPDF | 逐页提取文字，加 `[页码 N]` 标记 |
| DOCX | python-docx | 提取段落文字 + 表格文字 |
| MD | markdown + BeautifulSoup | Markdown→HTML→纯文本 |
| TXT | (内置) | UTF-8 直接读取 |

### 6.9 `app/pipeline/splitter.py` — 文本分块

- `split_by_fixed_size` — 按固定字符数切分
- `split_by_recursive` — 递归分块（优先在段落/句子边界断开）
  - 先按段落分
  - 超长段落按句子分
  - 超大句子再暴力切
- 默认使用递归分块（recursive），分块大小 500，重叠 50

### 6.10 `app/pipeline/ingester.py` — 入仓流水线

完整流程：
1. 从 MinIO 下载文件
2. 解析文档
3. 清洗文本
4. 分块
5. BGE-M3 批量向量化
6. 写入 Milvus（向量数据库）
7. 返回 chunk 数据给调用方写入 PostgreSQL

### 6.11 `app/services/auth_service.py` — 认证服务

- 密码哈希：SHA-256 + 32 字节随机盐
- 存储格式：`{salt}${hash}`
- 注册：检查用户名/邮箱不重复，创建用户
- 登录：验证密码，签发 JWT（有效期 24 小时）

### 6.12 `app/services/chat_service.py` — 问答服务

RAG 问答的完整编排：
1. 保存用户问题到数据库
2. 加载对话历史（最近 10 条）
3. 从 PG 加载 chunks 构建 BM25 索引
4. 执行混合检索（向量 + BM25）
5. 重排序
6. 构建上下文 + 历史 → 调用 LLM 流式生成
7. 保存 AI 回答到数据库（含引用来源）
8. 返回完成事件

### 6.13 `app/repositories/vector_repo.py` — Milvus 操作

- 使用 pymilvus 3.0 显式 schema
- Collection 字段：`id`(主键), `embedding`(1024维向量), `kb_id`, `doc_id`, `chunk_content`, `metadata_`
- HNSW 索引，IP（内积）相似度
- 每次操作打开/关闭连接，不保持长连接
- `insert()` 单条插入（每次一个 chunk）
- `search()` 按知识库 ID 过滤，返回指定字段
- `delete_by_doc()` / `delete_by_kb()` 批量删除

---

## 7. 前端每个页面的详细说明

### 7.1 登录/注册页面 (`LoginPage.tsx`)

- 紫色渐变背景
- 中间白色卡片，包含两个标签页：
  - **登录**：用户名 + 密码 → 登录
  - **注册**：用户名 + 邮箱 + 密码（至少 6 位）→ 注册并自动登录
- 登录成功后，JWT Token、用户名、用户 ID 存入 `localStorage`
- 自动跳转到知识库页面
- Token 过期（401）会自动跳回登录页

### 7.2 知识库管理页面 (`KBListPage.tsx`)

- 顶部深色导航栏：显示系统名 + 用户名 + 退出按钮
- 主体：知识库列表表格
  - 列：名称、描述、文档数、创建时间、操作
  - 每行操作按钮：
    - **管理文档** → 弹出文档管理窗口
    - **开始问答** → 创建对话并跳转到聊天页
    - **删除** → 确认后删除知识库
- 右上角 **+创建知识库** 按钮
  - 弹出表单：名称（必填）、描述、分块大小（100-2000，默认 500）

**文档管理弹窗：**
- 拖拽上传区域：支持 PDF/Word/Markdown/TXT
- 上传后显示处理状态标签：等待处理 → 处理中 → 已完成/失败
- 文档列表表格：文件名、类型、状态、分块数、上传时间
- 可删除单个文档

### 7.3 问答聊天页面 (`ChatPage.tsx`)

- 左侧边栏：对话列表
  - 可以新建/删除对话
  - 每个对话有一个标题（自动取第一个问题前 30 字）
- 右侧主体：聊天区域
  - 对话历史消息（用户头像 + AI 头像）
  - AI 回答用 Markdown 渲染（支持标题、列表、粗体等）
  - 每条 AI 回答下方显示引用来源
- 底部输入框：
  - 输入问题，按回车发送
  - 发送后按钮变成停止按钮（可中断生成）
  - 回答以打字机效果实时流式输出

---

## 8. API 接口完整列表

所有接口前缀：`/api/v1`
除了认证接口外，所有接口都需要在请求头中携带 JWT：
```
Authorization: Bearer <token>
```

### 8.1 认证

| 方法 | 路径 | 说明 | 请求体 |
|------|------|------|--------|
| POST | `/auth/register` | 注册 | `{username, email, password}` |
| POST | `/auth/login` | 登录 | `{username, password}` |

**返回：** `{access_token, token_type: "bearer", user_id, username}`

### 8.2 知识库

| 方法 | 路径 | 说明 | 参数 |
|------|------|------|------|
| POST | `/knowledge-bases` | 创建知识库 | `{name, description?, chunk_size?, chunk_overlap?}` |
| GET | `/knowledge-bases` | 列出我的知识库 | `?page=1&page_size=20` |
| GET | `/knowledge-bases/{kb_id}` | 查看单个知识库 | — |
| PUT | `/knowledge-bases/{kb_id}` | 修改知识库 | `{name?, description?, chunk_size?, chunk_overlap?}` |
| DELETE | `/knowledge-bases/{kb_id}` | 删除知识库 | — |

### 8.3 文档

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/knowledge-bases/{kb_id}/documents` | 上传文档（multipart/form-data，字段名 `file`） |
| GET | `/knowledge-bases/{kb_id}/documents` | 文档列表 |
| DELETE | `/knowledge-bases/{kb_id}/documents/{doc_id}` | 删除文档 |

**上传返回：** `{document_id, filename, status, chunk_count, error}`

### 8.4 对话

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/conversations` | 创建对话 `{kb_id, title?}` |
| GET | `/conversations` | 对话列表 |
| DELETE | `/conversations/{conv_id}` | 删除对话 |
| GET | `/conversations/{conv_id}/messages` | 获取对话历史消息 |

### 8.5 问答（SSE 流式）

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/conversations/{conv_id}/chat` | 发送问题，流式返回 `{question, kb_id}` |

**SSE 事件类型：**

| 事件 | 数据 | 含义 |
|------|------|------|
| `token` | `{"content": "一"}` | 每次吐一个字 |
| `done` | `{"sources": [...]}` | 回答结束，附带来源 |
| `error` | `{"message": "..."}` | 出错了 |

---

## 9. 启动方式（三步）

在 `D:\Graduation Project\` 目录下，**按顺序**双击运行：

### 第一步：双击 `start_docker.bat`

```
作用：启动所有基础设施
包含：PostgreSQL、Milvus、MinIO、Redis、etcd
耗时：约 10 秒
```

看到每个容器状态都是 "Up" 就成功了。

### 第二步：双击 `start_backend.bat`

```
作用：启动 FastAPI 后端服务器
地址：http://localhost:8000
耗时：首次约 40-60 秒（需要加载 AI 模型），之后约 15 秒
```

看到 `Uvicorn running on http://0.0.0.0:8000` 就成功了。

### 第三步：双击 `start_frontend.bat`

```
作用：启动 React 前端页面
地址：http://localhost:3000
耗时：约 30 秒（首次编译 TypeScript）
```

看到 `Compiled successfully!` 就成功了。

### ✅ 然后打开浏览器访问：`http://localhost:3000`

---

## 10. 使用教程

### 第一次使用

1. 浏览器打开 `http://localhost:3000`
2. 点击**「注册」**标签
3. 输入用户名（随便起，比如 `admin`）、邮箱、密码（至少 6 位）
4. 点击**「注册」**，成功后自动登录

### 上传文档

1. 点击右上角蓝色的 **「+ 创建知识库」**
2. 输入名称（比如「公司规章制度」），点击确定
3. 在知识库列表中，点击该知识库右边的 **「管理文档」**
4. 把 PDF/Word/Markdown/TXT 文件拖入上传区域（或点击选择文件）
5. 等待状态变成绿色 **「已完成」**

> 📂 测试文件：`D:\Graduation Project\test_doc\学生手册.txt`

### 开始问答

1. 在知识库列表中，点击知识库右边的蓝色 **「开始问答」**
2. 进入聊天页面，在底部输入框输入问题
3. 按回车发送，AI 会逐字输出回答
4. 回答下方会显示引用了哪些文档片段

### 问题示例

```
学生手册的主要内容是什么？
奖学金有几个等级？
考试作弊会有什么后果？
毕业需要满足什么条件？
```

---

## 11. 配置说明

配置文件：`D:\Graduation Project\backend\.env`

### 数据库相关

```
DATABASE_URL=postgresql+asyncpg://rag_user:rag_password@localhost:5432/rag_knowledge
MILVUS_HOST=localhost
MILVUS_PORT=19530
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
REDIS_URL=redis://localhost:6379/0
```

### AI 模型相关

```
OPENAI_API_KEY=sk-xxxxxxxx     ← DeepSeek API Key（需要你自己申请）
OPENAI_MODEL=deepseek-chat     ← 可以换成其他 OpenAI 兼容模型
OPENAI_BASE_URL=https://api.deepseek.com/v1
```

> 如果想用 **OpenAI 官方的 GPT-4o**，把上面两行改成：
> ```
> OPENAI_API_KEY=sk-your-openai-key
> OPENAI_MODEL=gpt-4o
> OPENAI_BASE_URL=https://api.openai.com/v1
> ```

### 分块与检索参数

```
CHUNK_SIZE=500         ← 文本分块大小（字）
CHUNK_OVERLAP=50       ← 块间重叠字数
MAX_UPLOAD_SIZE_MB=50  ← 最大上传文件大小
RETRIEVAL_TOP_K=20     ← 检索召回数
RERANK_TOP_K=5         ← 重排序后保留数
```

### JWT 安全

```
JWT_SECRET_KEY=your-jwt-secret-change-this-in-production
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

---

## 12. 常见问题排查

### Q: 浏览器打不开 `http://localhost:3000`

先检查：
1. Docker Desktop 是否在运行？（任务栏右下角鲸鱼图标）
2. 三个 bat 文件是否都双击执行了？
3. 等够时间了没有？（后端首次启动要 40-60 秒）

### Q: 上传文档显示"失败"

可能原因：
- Docker 服务没全部启动（在命令行执行 `docker ps` 检查）
- 文件太大了（默认限制 50MB）
- 文件类型不支持（只支持 PDF/Word/Markdown/TXT）
- 文件内容全是图片，没有文字

### Q: 问答报错"检索失败"

检查是否已经成功上传了文档（文档状态必须是绿色"已完成"）。

### Q: 问答没有反应 / 回答不相关

- 检查 DeepSeek API Key 是否正确（`.env` 文件中的 `OPENAI_API_KEY`）
- 检查有没有成功上传包含相关内容的文档
- 换个问法试试

### Q: 电脑重启后怎么重新启动？

1. 先打开 Docker Desktop
2. 按顺序双击 `start_docker.bat` → `start_backend.bat` → `start_frontend.bat`
3. 之前上传的文档和数据都在，不用重新上传

### Q: 想把系统分享给局域网其他人用？

前端开发模式下，其他人可以通过 `http://你的IP:3000` 访问（npm start 会自动显示网络地址）。

### Q: 怎么完全清空数据重新开始？

```bash
docker compose down -v   # 删除所有容器和数据卷
docker compose up -d     # 重新创建
```

这会清空所有数据库、上传的文档、用户等，一切从头开始。
