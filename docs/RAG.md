# RAG 检索增强生成 — 架构文档

> DeepClassify 的 RAG 系统将工程文档向量化，支持自然语言语义搜索。

## 整体架构

```
工程文档 (MD)
    │
    ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  chunker.py  │───▶│ embedder.py  │───▶│vector_store  │
│  文档分块     │    │  文本→向量    │    │  ChromaDB    │
└──────────────┘    └──────────────┘    └──────────────┘
                                               │
                     ┌──────────────┐          │
                     │  SQLite FTS5 │◀─────────┤  indexer.py 双写
                     └──────┬───────┘          │
                            │                  │
                            ▼                  ▼
                     ┌──────────────────────────────┐
                     │       retriever.py            │
                     │  语义搜索 + 关键词 = RRF融合   │
                     └──────────────┬───────────────┘
                                    │
                                    ▼
                            ┌──────────────┐
                            │  /api/v1/    │
                            │   search     │
                            └──────────────┘
```

## 1. 嵌入模型 — `src/rag_engine/embedder.py`

### 模型信息

| 属性 | 值 |
|------|-----|
| 模型名 | `all-MiniLM-L6-v2` |
| 维度 | 384 |
| 大小 | ~80MB |
| 框架 | sentence-transformers |
| 缓存位置 | `data/model_cache/` |
| 可配置 | `config.yaml` → `rag.embedding_model` |

### 核心函数

```python
# 加载模型（离线优先）
_load_model_sync()
  → 检测 data/model_cache/ 是否有缓存
  → 有缓存 → local_files_only=True（不联网）
  → 无缓存 → 尝试下载，8秒超时

# 单文本嵌入
embed_text("FOC 电机控制 STM32")
  → [0.023, -0.015, 0.087, ...]  # 384 维浮点向量

# 批量嵌入
embed_batch(["text1", "text2", ...])
  → [[...384维...], [...384维...], ...]
```

### 降级策略

模型不可用时（网络不通/下载失败），搜索自动降级为纯 FTS5 关键词匹配，不影响基本使用。

## 2. 文档分块 — `src/rag_engine/chunker.py`

### 分块策略

```
MD 文档全文
    │
    ▼
按 ## 和 ### 标题切分为 section
    │  每个 section 保留标题作为上下文
    ▼
每节按 1000 字符再切分（保持段落完整）
    │  相邻块重叠 200 字符
    ▼
[{text, section_title, chunk_index}, ...]
```

### 配置

```yaml
rag:
  chunk_size: 1000      # 每块最大字符数
  chunk_overlap: 200    # 相邻块重叠字符数
```

### 示例

```
# FOC_Motor_Driver.md

## 📋 概述
这是一个基于STM32的FOC电机控制工程...

## 🛠️ 技术栈
- 语言: C, CMake
- 框架: STM32-HAL
...

        ↓ chunk_document()

[
  {text: "## 概述\n这是一个基于STM32...", section_title: "概述"},
  {text: "## 技术栈\n- 语言: C, CMake...", section_title: "技术栈"},
  ...
]
```

## 3. 向量存储 — `src/rag_engine/vector_store.py`

### ChromaDB

| 属性 | 值 |
|------|-----|
| 数据库 | ChromaDB (PersistentClient) |
| 存储位置 | `data/vectordb/` |
| Collection | `deepclassify_projects` |
| 距离度量 | cosine |

### 核心操作

```python
# 批量写入
add_chunks(ids, embeddings, documents, metadatas)
  → collection.add(...)

# 语义搜索
search_similar(query_embedding, top_k=10)
  → collection.query(query_embeddings=[...], n_results=10)
  → 返回: [{id, document, metadata, score}, ...]

# 删除工程
delete_by_project(project_id)
  → collection.delete(where={"project_id": project_id})
```

### 元数据结构

每个向量附带元数据：
```json
{
  "project_id": "uuid",
  "project_name": "FOC_Motor_Driver",
  "section_title": "概述",
  "chunk_index": 0
}
```

## 4. 索引编排 — `src/rag_engine/indexer.py`

### 索引流程

```
index_project(project_id)
    │
    ├─ 1. 从 SQLite 获取文档内容
    │
    ├─ 2. chunk_document(content) → N 个 chunk
    │
    ├─ 3. embed_batch(texts) → N 个向量
    │      ↓ 失败？→ 跳过后两步，仅存 SQLite
    │
    ├─ 4. add_chunks() → ChromaDB
    │
    └─ 5. save_search_chunks() → SQLite (FTS5 关键词索引)
```

### 调用时机

- **工程处理完成时** — pipeline 自动调用 `index_project()`
- **手动重建** — `POST /api/v1/system/reindex` → `reindex_all()`
- **删除工程** — 自动调用 `deindex_project()`

### SQLite FTS5

```sql
-- 虚拟表（自动同步）
CREATE VIRTUAL TABLE search_chunks_fts USING fts5(
    chunk_text, section_title,
    content='search_chunks', content_rowid='rowid'
);

-- 触发器：INSERT/DELETE 自动同步
CREATE TRIGGER search_chunks_ai AFTER INSERT ON search_chunks ...
CREATE TRIGGER search_chunks_ad AFTER DELETE ON search_chunks ...
```

## 5. 混合检索 — `src/rag_engine/retriever.py`

### 检索流程

```
用户输入: "FOC 电机控制 STM32"
        │
        ├──────────────────┐
        ▼                  ▼
┌──────────────┐   ┌──────────────┐
│  语义搜索     │   │  关键词搜索   │
│  ChromaDB    │   │  SQLite FTS5 │
│              │   │              │
│ embed(query) │   │ MATCH query  │
│ → cosine sim │   │ → BM25-like  │
└──────┬───────┘   └──────┬───────┘
       │                  │
       └────────┬─────────┘
                ▼
       ┌──────────────┐
       │  RRF 融合     │
       │  Reciprocal   │
       │  Rank Fusion  │
       └──────┬───────┘
              ▼
       ┌──────────────┐
       │  按工程去重    │
       │  聚合匹配片段  │
       └──────┬───────┘
              ▼
       [{project_name, score, matched_chunks, source}, ...]
```

### RRF 公式

```
RRF_score(doc) = Σ 1/(k + rank_i)

k = 60 (常数)
rank_i = 文档在第 i 个排序列表中的位置

最终按 RRF_score 降序排列
```

### 搜索结果结构

```json
{
  "results": [
    {
      "project_name": "FOC_Motor_Driver",
      "best_score": 1.0,
      "source": "semantic",
      "matched_chunks": [
        {
          "text": "基于STM32F407的FOC矢量控制...",
          "section": "概述",
          "score": 0.92
        }
      ]
    }
  ],
  "total": 1,
  "search_time_ms": 15
}
```

## 6. API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/api/v1/search` | RAG 混合搜索 |
| `GET` | `/api/v1/search/suggestions?q=xxx` | 搜索建议 |
| `POST` | `/api/v1/system/reindex` | 重建全部索引 |
| `GET` | `/api/v1/system/health` | 查看 `vectordb_chunks` |

## 7. 文件索引

| 文件 | 职责 |
|------|------|
| `src/rag_engine/embedder.py` | 模型加载、文本→向量 |
| `src/rag_engine/chunker.py` | MD 文档按标题分块 |
| `src/rag_engine/vector_store.py` | ChromaDB 读写 |
| `src/rag_engine/indexer.py` | 索引编排（双写 ChromaDB + SQLite） |
| `src/rag_engine/retriever.py` | 混合检索（语义+关键词+RRF） |
| `src/storage/database.py` | FTS5 虚拟表创建 |
| `src/storage/repository.py` | `save_search_chunks()` / `get_search_chunks()` |
| `src/pipeline.py` | 管道中调用 `index_project()` |
| `src/api/routes/search.py` | 搜索 API |
| `src/api/routes/system.py` | 重建索引 API |
| `config.yaml` | `rag:` 配置段 |
| `data/vectordb/` | ChromaDB 持久化 |
| `data/model_cache/` | 嵌入模型缓存 |

## 8. 模型替换

详见 [EMBEDDING_MODEL.md](./EMBEDDING_MODEL.md)

```yaml
# config.yaml
rag:
  embedding_model: "all-MiniLM-L6-v2"  # 改这里切换模型
```

```bash
# 下载新模型
uv run python -c "
from sentence_transformers import SentenceTransformer
SentenceTransformer('bge-large-zh-v1.5', cache_folder='data/model_cache')
"

# 重建索引
curl -X POST http://127.0.0.1:8765/api/v1/system/reindex
```
