# 嵌入模型下载与切换指南

## 默认模型

`all-MiniLM-L6-v2` — sentence-transformers 出品，384 维向量，约 80MB。

## 存储位置

```
data/model_cache/    ← DeepClassify 指定缓存
```

如果该目录为空或不存在 → 模型未下载成功 → 搜索降级为 FTS5 关键词模式。

## 下载模型

### 国内用户（HuggingFace 镜像）

```bash
# 设置镜像
set HF_ENDPOINT=https://hf-mirror.com

# 下载模型
uv run python -c "
from sentence_transformers import SentenceTransformer
m = SentenceTransformer('all-MiniLM-L6-v2',
    cache_folder='data/model_cache')
print('下载成功, 维度:', m.get_sentence_embedding_dimension())
"
```

### 海外用户（直连）

```bash
uv run python -c "
from sentence_transformers import SentenceTransformer
m = SentenceTransformer('all-MiniLM-L6-v2',
    cache_folder='data/model_cache')
print('OK')
"
```

### 验证

```bash
uv run python -c "
from sentence_transformers import SentenceTransformer
m = SentenceTransformer('all-MiniLM-L6-v2', cache_folder='data/model_cache')
vec = m.encode('你好')
print(f'维度: {len(vec)}, 前5位: {vec[:5]}')
"
```

输出类似 `维度: 384, 前5位: [0.02 -0.01 0.05 ...]` 即成功。

### 重建索引

模型下载后，在设置页点击 **重建全部索引**，或调用 API：

```bash
curl -X POST http://127.0.0.1:8765/api/v1/system/reindex
```

索引完成后搜索自动升级为 **语义 + 关键词混合模式**。

## 切换模型

编辑 `config.yaml`：

```yaml
rag:
  embedding_model: "你的模型名"   # 改这里
```

常用的替代模型：

| 模型 | 维度 | 大小 | 适用场景 |
|------|------|------|----------|
| `all-MiniLM-L6-v2` | 384 | 80MB | **默认**，中英文通用 |
| `paraphrase-multilingual-MiniLM-L12-v2` | 384 | 420MB | 多语言混合 |
| `bge-large-zh-v1.5` | 1024 | 1.3GB | 中文为主，效果更好 |
| `all-mpnet-base-v2` | 768 | 420MB | 英文为主，质量更高 |

改完后执行下载 + 重建索引：

```bash
# 1. 下载新模型
uv run python -c "
from sentence_transformers import SentenceTransformer
# 从 config.yaml 读取的模型名
SentenceTransformer('bge-large-zh-v1.5', cache_folder='data/model_cache')
"

# 2. 重建索引
curl -X POST http://127.0.0.1:8765/api/v1/system/reindex
```

## 故障排查

| 现象 | 原因 | 解决 |
|------|------|------|
| 下载超时 | 网络不通 | 用镜像 `HF_ENDPOINT=https://hf-mirror.com` |
| `vectordb_chunks: 0` | 模型未就绪 | 下载模型 → 重建索引 |
| 搜索慢 | 模型太大 | 换回 `all-MiniLM-L6-v2` |
| 中文搜索不准 | 模型偏英文 | 换 `bge-large-zh-v1.5` |

## 确认当前状态

```bash
curl http://127.0.0.1:8765/api/v1/system/health
# 看 "vectordb_chunks": N  — N > 0 表示语义索引已建立
```
