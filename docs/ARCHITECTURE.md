# DeepClassify — 本地代码工程管理 Agent 架构设计

> **设计原则**: 本地优先 · 事件驱动 · 模块解耦 · 渐进增强

---

## 目录

1. [系统概览](#1-系统概览)
2. [核心设计决策](#2-核心设计决策)
3. [技术选型](#3-技术选型)
4. [系统架构](#4-系统架构)
5. [组件详细设计](#5-组件详细设计)
6. [数据模型](#6-数据模型)
7. [分类体系设计](#7-分类体系设计)
8. [RAG 检索设计](#8-rag-检索设计)
9. [API 设计](#9-api-设计)
10. [前端设计](#10-前端设计)
11. [目录结构](#11-目录结构)
12. [部署与运行](#12-部署与运行)

---

## 1. 系统概览

DeepClassify 是一个**本地优先**的代码工程智能管理 Agent。用户只需将工程文件夹拖入指定目录，系统便会：

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  拖入工程     │───▶│  自动扫描     │───▶│  智能分类     │───▶│  生成文档     │
│  (inbox/)    │    │  (Scanner)   │    │ (Classifier) │    │ (Documentor)│
└──────────────┘    └──────────────┘    └──────────────┘    └──────────────┘
                                                                     │
                                                                     ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  用户检索     │◀───│  RAG 引擎    │◀───│  向量索引     │◀───│  归档存储     │
│  (Web UI)    │    │  (Retriever) │    │  (ChromaDB)  │    │  (projects/) │
└──────────────┘    └──────────────┘    └──────────────┘    └──────────────┘
```

### 核心功能

| 功能 | 描述 |
|------|------|
| 🔍 **自动识别** | 扫描工程文件结构、构建配置、依赖声明，自动判断工程类型 |
| 🏷️ **层次分类** | 多级分类（如：先分嵌入式或者agent或者zynq等；再细分嵌入式 → STM32 → 电机控制） |
| 📝 **文档生成** | 自动生成 Markdown 格式的工程说明文档 |
| 🤖 **RAG 检索** | 基于语义理解的自然语言搜索，找到相关工程 |
| 🎨 **干净界面** | Web 仪表盘，支持浏览、搜索、查看工程详情 |

---

## 2. 核心设计决策

### 2.1 为什么本地优先？

- **隐私安全**: 代码工程不离开本机，不上传任何云端
- **离线可用**: 不依赖网络连接，随时随地工作
- **响应速度**: 无网络延迟，毫秒级响应
- **零成本**: 无 API 调用费用，免费使用

### 2.2 分类策略：AI 主导 + 规则辅助

核心理念：**顶层大类（嵌入式 / Agent / FPGA / Web…）由 AI 自主判断，规则仅用于快速预筛和结果校验。** 不预设死板的规则优先级 — AI 读完关键源文件后自己决定 "这个工程是什么"，规则负责在 AI 不可用时兜底，以及在 AI 给出结果后做一致性验证。

```
输入工程
    │
    ▼
┌──────────────────┐
│  Stage 1: 快速预筛 │  ← 规则引擎提取硬指纹（.ioc / .xpr / package.json…）
│  (Rule Pre-filter)│     生成结构化线索，不直接决定最终分类
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  Stage 2: AI 分类 │  ← ★ 核心环节：LLM 读取关键源文件 + 指纹线索
│  (LLM Classifier) │     自主判断工程类型、领域、子领域
│                   │     输出：分类路径 + 置信度 + 判断依据
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│  Stage 3: 规则校验 │  ← 规则引擎验证 AI 结果是否与硬指纹一致
│  (Rule Validator) │     若矛盾 → 标记低置信度 / 请求用户确认
└────────┬─────────┘
         │
         ▼
    最终分类结果 + 置信度 + 判断理由
```

**AI 不可用时的降级路径**：纯规则模式兜底，保证离线也能用。

### 2.3 为什么 AI 主导而非规则主导？

传统规则分类（如 "检测到 `.ioc` → STM32"）的问题：
- **覆盖盲区**：新框架、自研框架、混合工程无法识别
- **维护成本**：每新增一种工程类型，需要写新规则
- **误判风险**：工程可能引用 STM32 库但实际是 PC 仿真器

AI 主导的优势：
- **语义理解**：能读懂代码意图，"这段代码在控制电机" 而非 "目录名含 motor"
- **自适应**：面对陌生框架也能推理，不需要预设规则
- **可解释**：输出分类依据，用户可以看到判断理由

规则的保留价值：
- **硬指纹校验**：`.ioc` 一定是 STM32，`package.json` 一定有 Node 依赖
- **离线兜底**：无 LLM 时仍可工作
- **性能优化**：预筛减少需要 LLM 分析的文件量

### 2.4 架构模式：Pipeline + Event-Driven

```
FileSystemEvent
    │
    ▼
[Watcher] ──▶ [Validator] ──▶ [Scanner] ──▶ [Classifier] ──▶ [Documentor] ──▶ [Indexer]
    │              │              │               │                │               │
    └──────────────┴──────────────┴───────────────┴────────────────┴───────────────┘
                                     │
                              Event Bus (内部消息总线)
                                     │
                              [WebSocket] ──▶ [Frontend] 实时状态推送
```

- 每个处理阶段是独立的、可替换的模块
- 通过内部 Event Bus 解耦，便于：
  - 独立测试每个环节
  - 失败重试某个环节
  - 手动触发重新分类/重新索引

---

## 3. 技术选型

### 3.1 后端

| 组件 | 技术 | 理由 |
|------|------|------|
| **语言** | Python 3.12+ | AI/ML 生态最佳，文件操作便捷 |
| **包管理** | uv (Astral) | 极速依赖解析，替代 pip + venv + pyenv |
| **文件监听** | watchdog | 跨平台，成熟稳定 |
| **Web 框架** | FastAPI | 高性能，自动文档，WebSocket 支持 |
| **ORM** | SQLAlchemy 2.0 | 成熟，异步支持，与 SQLite 配合好 |
| **数据库** | SQLite | 零配置，本地化，足够此场景 |
| **向量数据库** | ChromaDB | 轻量本地运行，Python 原生 |
| **嵌入模型** | sentence-transformers (all-MiniLM-L6-v2) | 本地运行，384 维，效果足够好 |
| **LLM (核心)** | Ollama (llama3.1+) / Claude API | AI 主导分类；本地隐私 or 云端高质可切换 |
| **任务队列** | 内置 Event Bus + asyncio | 轻量，无需 Redis |
| **模板引擎** | Jinja2 | MD 模板渲染 |

### 3.2 前端

| 组件 | 技术 | 理由 |
|------|------|------|
| **框架** | React 18 + TypeScript | 生态丰富，类型安全 |
| **构建** | Vite | 极快开发体验 |
| **样式** | Tailwind CSS | 原子化 CSS，快速构建干净 UI |
| **状态管理** | Zustand | 轻量，简单 |
| **Markdown** | react-markdown + remark-gfm | 渲染 MD 文档 |
| **图表** | recharts | 仪表盘统计图表 |
| **搜索** | 自定义 + 防抖 | 对接后端 RAG API |

### 3.3 为什么不选的其他方案

| 未选方案 | 理由 |
|----------|------|
| Electron | 太重（~200MB），Web UI 足够 |
| PostgreSQL | 需要额外安装服务，SQLite 够用 |
| Redis | 文件监听场景不需要消息持久化 |
| Pinecone/Weaviate | 云服务，违背本地优先原则 |
| LangChain | 此场景过重，自建 RAG pipeline 更轻更可控 |
| Docker | 增加复杂度，用户直接 `uv sync` + `npm install` 即可 |
| pip/venv | uv 更快（Rust 实现），统一依赖解析 + 虚拟环境管理 |

---

## 4. 系统架构

### 4.1 分层架构图

```
┌─────────────────────────────────────────────────────────────┐
│                      Web UI (React)                         │
│   Dashboard  │  Browse  │  Search  │  Detail  │  Settings   │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP REST + WebSocket
┌──────────────────────────┴──────────────────────────────────┐
│                    API Layer (FastAPI)                       │
│   /projects  │  /search  │  /taxonomy  │  /system           │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────┴──────────────────────────────────┐
│                     Service Layer                            │
│  ┌──────────┐ ┌──────────┐ ┌───────────┐ ┌──────────────┐ │
│  │ Watch    │ │ Scanner  │ │Classifier │ │ Documentor   │ │
│  │ Service  │ │          │ │           │ │              │ │
│  └────┬─────┘ └────┬─────┘ └─────┬─────┘ └──────┬───────┘ │
│       │             │             │               │         │
│       └─────────────┴──────┬──────┴───────────────┘         │
│                            │                                │
│                     ┌──────┴──────┐                         │
│                     │  Event Bus  │                         │
│                     └──────┬──────┘                         │
│                            │                                │
│  ┌──────────┐    ┌────────┴───────┐    ┌───────────────┐  │
│  │ RAG      │    │   Storage      │    │   LLM         │  │
│  │ Engine   │    │   (SQLite)     │    │   Provider    │  │
│  └──────────┘    └────────────────┘    └───────────────┘  │
└─────────────────────────────────────────────────────────────┘
                           │
┌──────────────────────────┴──────────────────────────────────┐
│                     Data Layer                               │
│  ┌───────────┐  ┌────────────┐  ┌──────────┐  ┌──────────┐│
│  │ data/     │  │ data/      │  │ data/    │  │ data/    ││
│  │ inbox/    │  │ projects/  │  │ docs/    │  │ vectordb/││
│  └───────────┘  └────────────┘  └──────────┘  └──────────┘│
│                     │                                        │
│              ┌──────┴──────┐                                │
│              │ database.   │                                │
│              │ sqlite      │                                │
│              └─────────────┘                                │
└─────────────────────────────────────────────────────────────┘
```

### 4.2 核心流程时序

```
用户           inbox/         Watcher       Scanner      Classifier   Documentor    RAG Engine    Storage
 │               │               │             │             │             │             │             │
 │──拖入工程────▶│               │             │             │             │             │             │
 │               │──FS Event────▶│             │             │             │             │             │
 │               │               │──debounce──┤             │             │             │             │
 │               │               │──validate──┤             │             │             │             │
 │               │               │             │             │             │             │             │
 │               │               │──scan───────────────────▶│             │             │             │
 │               │               │             │             │             │             │             │
 │               │               │◀──fingerprint────────────│             │             │             │
 │               │               │             │             │             │             │             │
 │               │               │──classify─────────────────────────────▶│             │             │
 │               │               │             │             │             │             │             │
 │               │               │◀──classification path──────────────────│             │             │
 │               │               │             │             │             │             │             │
 │               │               │──generate doc──────────────────────────────────────▶│             │
 │               │               │             │             │             │             │             │
 │               │               │◀──MD document────────────────────────────────────────│             │
 │               │               │             │             │             │             │             │
 │               │               │──index──────────────────────────────────────────────────────────▶│
 │               │               │             │             │             │             │             │
 │               │               │──store────────────────────────────────────────────────────────────▶│
 │               │               │             │             │             │             │             │
 │               │──move to────▶│             │             │             │             │             │
 │               │  projects/   │             │             │             │             │             │
 │               │               │             │             │             │             │             │
 │               │               │──WebSocket push to UI──────────────────▶│             │             │
```

---

## 5. 组件详细设计

### 5.1 Watch Service（文件监听服务）

**职责**: 监听 `data/inbox/` 目录，检测新工程并触发处理流程。

```
watch_service/
├── watcher.py      # watchdog Observer，监听目录创建事件
├── validator.py    # 验证是否为有效代码工程
└── handler.py      # 事件处理，发布到 Event Bus
```

**关键逻辑**:

```python
# watcher.py — 核心思路
class InboxHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            # 防抖：等待文件复制完成（debounce 10s）
            self.debounce_timer = Timer(10.0, self.process, [event.src_path])
            self.debounce_timer.start()

    def process(self, path):
        if is_valid_project(path):       # 有 >= 3 个源文件，或包含项目配置文件
            event_bus.emit('project.detected', {'path': path})
        else:
            logger.info(f"跳过非工程目录: {path}")
```

**防抖策略**: 大文件夹复制可能需要数十秒，采用 `inotify` 的 `IN_CLOSE_WRITE` 等效机制，目录无变化 10 秒后触发。

### 5.2 Scanner（工程扫描器）

**职责**: 遍历工程目录，生成结构化 "工程指纹"。

```
scanner/
├── file_scanner.py        # 目录遍历，统计文件类型和数量
├── language_detector.py   # 编程语言检测（扩展名 + shebang + 内容分析）
├── framework_detector.py  # 框架识别（package.json, CMakeLists.txt 等）
├── config_parser.py       # 解析构建/配置文件
└── fingerprint.py         # 聚合所有信息生成指纹
```

**工程指纹 (Fingerprint) 结构**:

```python
@dataclass
class ProjectFingerprint:
    # 基本信息
    name: str                          # 目录名
    total_files: int                   # 总文件数
    total_size_bytes: int              # 总大小
    tree_depth: int                    # 目录深度

    # 语言分布 {"Python": 45, "C": 23, "Markdown": 5}
    language_distribution: dict[str, int]

    # 检测到的框架 ["STM32-HAL", "FreeRTOS"]
    frameworks: list[str]

    # 构建系统 ["CMake", "Makefile"]
    build_systems: list[str]

    # 关键文件 [{path: "CMakeLists.txt", type: "build_config"}]
    key_files: list[dict]

    # 关键目录 ["Core/", "Drivers/", "Middlewares/"]
    key_directories: list[str]

    # 依赖列表（从 package.json / requirements.txt / CMakeLists 提取）
    dependencies: list[str]

    # 顶层 README 摘要（如存在）
    readme_summary: str | None
```

**框架检测规则示例**:

```python
FRAMEWORK_SIGNATURES = {
    "STM32-HAL": {
        "files": ["*.ioc"],
        "dirs": ["Drivers/STM32*_HAL_Driver", "Core/Src"],
        "keywords_in_cmake": ["STM32", "HAL"]
    },
    "Zynq": {
        "files": ["*.xpr", "*.v", "*.vhdl"],
        "dirs": ["*.sdk", "*.hw"],
        "keywords": ["vivado", "zynq", "xilinx"]
    },
    "LangChain": {
        "files": ["pyproject.toml", "requirements.txt"],
        "imports": ["langchain", "langchain_core"],
    },
    "React": {
        "files": ["package.json"],
        "dependencies": ["react", "next"],
        "dirs": ["src/components", "src/pages"]
    }
}
```

### 5.3 Classifier（分类引擎）★ 核心组件

**职责**: AI 主导判断工程的层次分类路径，规则负责预筛与校验。

```
classifier/
├── taxonomy.py           # 分类体系定义（从 YAML 加载，LLM 可自主扩展）
├── orchestrator.py       # 三阶段分类流程编排
├── llm_classifier.py     # ★ AI 分类核心：LLM 读取源码 → 输出分类
├── rule_prefilter.py     # 快速预筛：提取硬指纹线索
├── rule_validator.py     # 结果校验：硬指纹 vs AI 输出一致性检查
└── rules/                # 降级规则库（LLM 不可用时兜底）
    ├── base.py
    ├── embedded.py
    ├── ai_ml.py
    ├── web.py
    ├── mobile.py
    ├── fpga.py
    └── other.py
```

**三阶段分类流程**:

```python
class ClassificationOrchestrator:
    async def classify(self, fingerprint: ProjectFingerprint) -> ClassificationResult:
        # Stage 1: 快速预筛 — 提取硬指纹线索
        clues = await self.rule_prefilter.extract_clues(fingerprint)
        # clues = {"hard_signals": [".ioc", "HAL_Driver"], "suggested_l1": "embedded"}

        # Stage 2: AI 主导分类 — LLM 读取关键源码，自主判断
        if self.llm_available:
            result = await self.llm_classifier.classify(
                fingerprint=fingerprint,
                clues=clues,                    # 规则线索作为参考输入
                source_samples=self._read_key_sources(fingerprint)  # 关键源码片段
            )
            # LLM 自由输出: {l1: "embedded", l2: "stm32", l3: "motor-control",
            #                confidence: 0.93, reasoning: "基于main.c中FOC算法..."}

            # Stage 3: 规则校验 — 硬指纹一致性检查
            validation = await self.rule_validator.validate(result, clues)
            if not validation.consistent:
                result.confidence *= 0.5         # 降置信度
                result.warnings.append(validation.conflict_desc)

            return result

        # 降级路径: LLM 不可用时用纯规则
        return await self.rule_classifier.classify(fingerprint, clues)
```

**LLM 分类 Prompt 设计原则**:
- 输入：工程指纹（语言/框架/依赖/文件结构）+ 关键源码片段（前 200 行）
- 指令："你是代码工程分类专家。请判断这个工程的类型层次，不必拘泥于预设分类，你可以创建新的子类别。"
- 输出格式：严格的 JSON (l1/l2/l3/confidence/reasoning)
- 上下文：附带用户已有的分类树历史，LLM 可复用已有子类也可新建

### 5.4 Documentor（文档生成器）

**职责**: 基于工程指纹和分类结果，生成 Markdown 格式的工程说明文档。

```
documentor/
├── generator.py          # 文档生成主逻辑
├── summary.py            # 摘要提取
└── templates/            # Jinja2 模板
    ├── base.md.j2        # 通用模板
    ├── embedded.md.j2    # 嵌入式工程模板
    ├── ai_ml.md.j2       # AI/ML 工程模板
    ├── web.md.j2         # Web 工程模板
    └── default.md.j2     # 兜底模板
```

**生成文档结构**:

```markdown
# 工程名称

## 📋 概述
[自动生成的工程用途描述，1-3 段]

## 🏷️ 分类
- **一级分类**: 嵌入式系统
- **二级分类**: STM32
- **三级分类**: 电机控制
- **置信度**: 92%

## 🛠️ 技术栈
- **语言**: C (85%), Assembly (10%), Python (5%)
- **框架**: STM32-HAL, FreeRTOS
- **构建系统**: CMake, Makefile
- **MCU**: STM32F407VET6

## 📁 工程结构
[自动生成的主要目录树 + 关键文件说明]

## 📦 依赖
[检测到的外部依赖列表]

## 🔑 关键模块
[自动识别的主要代码模块和功能]

## 🚀 快速开始
[从 Makefile/CMakeLists/README 自动提取的构建指令]

## 📊 统计
- 总文件数: 245
- 代码行数: 12,340
- 最后修改: 2024-06-15

---
*此文档由 DeepClassify 自动生成于 2024-06-21 14:30:00*
```

### 5.5 RAG Engine（检索增强生成）

**职责**: 将所有工程的 MD 文档向量化，提供语义搜索能力。

```
rag_engine/
├── embedder.py           # 嵌入模型封装 (sentence-transformers)
├── chunker.py            # 文档分块策略
├── vector_store.py       # ChromaDB 操作封装
├── retriever.py          # 混合检索（语义 + 关键词）
└── indexer.py            # 索引管理（增量更新、删除）
```

**分块策略**:

```
MD 文档（全文）
    │
    ▼
按 ## 标题分块 (每个二级标题为一个 chunk)
    │
    ▼
每块附加元数据:
  { project_id, project_name, category_path, section_title }
    │
    ▼
生成嵌入 → 存入 ChromaDB
```

**检索流程**:

```python
class HybridRetriever:
    def search(self, query: str, top_k: int = 10) -> list[SearchResult]:
        # 1. 语义搜索: query → embedding → ChromaDB.similarity_search
        semantic_results = self.vector_store.similarity_search(query_embedding, k=top_k*2)

        # 2. 关键词搜索: BM25 / SQLite FTS5
        keyword_results = self.keyword_search(query)

        # 3. 融合排序 (Reciprocal Rank Fusion)
        combined = self.rrf_fusion(semantic_results, keyword_results)

        # 4. 返回 top_k，按工程去重
        return self._deduplicate_by_project(combined)[:top_k]
```

### 5.6 Storage（存储层）

```
storage/
├── database.py           # SQLAlchemy engine & session
├── models.py             # ORM 模型定义
├── repository.py         # CRUD 封装
└── migrations/           # Alembic 迁移脚本
```

### 5.7 API Layer（接口层）

```
api/
├── server.py             # FastAPI 应用入口
├── middleware.py          # CORS, 请求日志, 异常处理
└── routes/
    ├── projects.py       # 工程 CRUD
    ├── search.py         # RAG 搜索
    ├── taxonomy.py       # 分类树
    └── system.py         # 健康检查, 统计
```

### 5.8 Web UI（前端）

```
web_ui/
├── src/
│   ├── App.tsx
│   ├── main.tsx
│   ├── api/client.ts           # Axios 封装的 API 客户端
│   ├── types/index.ts          # TypeScript 类型定义
│   ├── stores/                 # Zustand stores
│   │   ├── projectStore.ts     # 工程列表状态
│   │   └── searchStore.ts      # 搜索状态
│   ├── hooks/                  # Custom hooks
│   │   ├── useProjects.ts
│   │   ├── useSearch.ts
│   │   └── useWebSocket.ts     # 实时状态更新
│   ├── components/             # 通用组件
│   │   ├── Layout.tsx          # 主布局 (侧边栏 + 内容区)
│   │   ├── Sidebar.tsx         # 导航侧边栏
│   │   ├── ProjectCard.tsx     # 工程卡片
│   │   ├── TaxonomyTree.tsx    # 分类树组件
│   │   ├── SearchBar.tsx       # 搜索栏
│   │   ├── MarkdownViewer.tsx  # MD 渲染器
│   │   ├── StatusBadge.tsx     # 状态标签
│   │   └── StatsCard.tsx       # 统计卡片
│   └── pages/                  # 页面
│       ├── Dashboard.tsx       # 仪表盘首页
│       ├── Browse.tsx          # 分类浏览
│       ├── Search.tsx          # 搜索页
│       ├── ProjectDetail.tsx   # 工程详情
│       └── Settings.tsx        # 设置页
```

---

## 6. 数据模型

### 6.1 核心表结构

```sql
-- 工程主表
CREATE TABLE projects (
    id              TEXT PRIMARY KEY,          -- UUID
    name            TEXT NOT NULL,             -- 工程名称（目录名）
    original_path   TEXT,                      -- 原始拖入路径
    stored_path     TEXT NOT NULL,             -- 归档存储路径
    status          TEXT NOT NULL DEFAULT 'detected',  -- detected|scanning|classifying|documenting|indexing|ready|error
    error_message   TEXT,                      -- 错误信息
    created_at      DATETIME NOT NULL,
    updated_at      DATETIME NOT NULL
);

-- 工程元数据（1:1）
CREATE TABLE project_metadata (
    id                  TEXT PRIMARY KEY,
    project_id          TEXT UNIQUE NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    languages           TEXT,                  -- JSON array: ["C", "Python"]
    frameworks          TEXT,                  -- JSON array: ["STM32-HAL", "FreeRTOS"]
    build_systems       TEXT,                  -- JSON array: ["CMake"]
    file_count          INTEGER,
    total_size_bytes    INTEGER,
    code_lines          INTEGER,
    tree_depth          INTEGER,
    dependencies        TEXT,                  -- JSON array
    key_files           TEXT,                  -- JSON: [{"path":"...", "type":"..."}]
    key_directories     TEXT,                  -- JSON array
    readme_summary      TEXT
);

-- 分类结果（1:N，支持重分类历史）
CREATE TABLE classifications (
    id              TEXT PRIMARY KEY,
    project_id      TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    category_l1     TEXT NOT NULL,            -- 一级: embedded
    category_l2     TEXT,                      -- 二级: stm32
    category_l3     TEXT,                      -- 三级: motor-control
    taxonomy_path   TEXT NOT NULL,            -- JSON: ["embedded", "stm32", "motor-control"]
    confidence      REAL NOT NULL DEFAULT 0.0,
    method          TEXT NOT NULL DEFAULT 'rule',  -- rule|llm|hybrid
    is_current      BOOLEAN NOT NULL DEFAULT 1,
    classified_at   DATETIME NOT NULL
);

-- 文档（1:1）
CREATE TABLE documents (
    id              TEXT PRIMARY KEY,
    project_id      TEXT UNIQUE NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    content         TEXT NOT NULL,            -- 完整 MD 内容
    summary         TEXT,                      -- 简短摘要（200字）
    generated_at    DATETIME NOT NULL,
    version         INTEGER NOT NULL DEFAULT 1
);

-- 搜索索引记录（1:N）
CREATE TABLE search_chunks (
    id              TEXT PRIMARY KEY,
    project_id      TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    chroma_id       TEXT NOT NULL,            -- ChromaDB 中的文档 ID
    chunk_text      TEXT NOT NULL,
    section_title   TEXT,                      -- 所属 MD 章节标题
    token_count     INTEGER,
    indexed_at      DATETIME NOT NULL
);

-- 分类标签（多对多，灵活标注）
CREATE TABLE tags (
    id              TEXT PRIMARY KEY,
    name            TEXT UNIQUE NOT NULL
);

CREATE TABLE project_tags (
    project_id      TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    tag_id          TEXT NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (project_id, tag_id)
);
```

---

## 7. 分类体系设计

### 7.1 三层分类树

```
📁 所有工程
│
├── 🖥️ embedded (嵌入式系统)
│   ├── stm32
│   │   ├── motor-control      (电机控制: FOC, BLDC, 步进电机)
│   │   ├── iot-sensor         (物联网/传感器: 温湿度, 环境监测)
│   │   ├── communication      (通信: CAN, UART, SPI, I2C, BLE)
│   │   ├── display            (显示: LCD, OLED, TFT 驱动)
│   │   ├── power               (电源管理: BMS, DC-DC)
│   │   └── general             (通用/模板工程)
│   ├── arduino
│   │   ├── sensor
│   │   ├── actuator
│   │   └── communication
│   ├── esp32
│   │   ├── iot
│   │   ├── ble-wifi
│   │   └── audio
│   ├── zynq
│   │   ├── hls                 (高层次综合)
│   │   ├── baremetal           (裸机)
│   │   └── linux-petalinux     (Petalinux)
│   └── risc-v
│
├── 🧠 ai-ml (人工智能/机器学习)
│   ├── agent
│   │   ├── langchain
│   │   ├── autogpt
│   │   ├── custom-agent
│   │   └── multi-agent
│   ├── llm
│   │   ├── fine-tuning         (微调)
│   │   ├── inference            (推理服务)
│   │   └── rag                  (RAG 应用)
│   ├── cv                      (计算机视觉)
│   ├── nlp                     (自然语言处理)
│   ├── training-pipeline       (训练流水线)
│   └── data-processing         (数据处理/ETL)
│
├── 🌐 web (Web 开发)
│   ├── frontend
│   │   ├── react
│   │   ├── vue
│   │   ├── angular
│   │   └── static
│   ├── backend
│   │   ├── fastapi
│   │   ├── flask-django
│   │   ├── express
│   │   └── spring
│   ├── fullstack
│   │   ├── nextjs
│   │   └── nuxt
│   └── extension               (浏览器插件)
│
├── 📱 mobile (移动开发)
│   ├── android
│   ├── ios
│   ├── flutter
│   └── react-native
│
├── 🎮 fpga (FPGA/数字逻辑)
│   ├── verilog
│   ├── vhdl
│   ├── hls
│   └── system-verilog
│
├── ⚙️ system (系统/底层)
│   ├── linux-kernel
│   ├── driver
│   ├── rtos
│   └── bootloader
│
├── 🛠️ tool (工具/脚本)
│   ├── cli
│   ├── automation
│   ├── devops
│   └── data-analysis
│
└── 📦 library (库/SDK)
    ├── c-cpp
    ├── python
    └── other
```

### 7.2 分类扩展机制

分类树定义在 YAML 配置文件中，用户可自定义扩展：

```yaml
# taxonomy.yaml — 用户可编辑
taxonomy:
  embedded:
    label: "嵌入式系统"
    icon: "cpu"
    children:
      stm32:
        label: "STM32"
        children: [motor-control, iot-sensor, communication, display, power, general]
      # 用户可在此添加新类型
      # nrf52:
      #   label: "nRF52"
      #   children: [ble, mesh, ant]
```

---

## 8. RAG 检索设计

### 8.1 检索架构

```
用户输入: "帮我找电机控制的FOC相关项目"
         │
         ▼
┌─────────────────────┐
│  Query Processor    │  ← 查询改写、扩展（中文 → 关键词）
│  (可选 LLM 增强)     │
└─────────┬───────────┘
          │
          ├──────────────────┐
          ▼                  ▼
┌─────────────────┐  ┌─────────────────┐
│  Semantic Search │  │  Keyword Search │
│  (ChromaDB)     │  │  (SQLite FTS5)  │
│                 │  │                 │
│  query → embed  │  │  FOC, 电机,     │
│  → cosine sim   │  │  控制, FOC矢量  │
└────────┬────────┘  └────────┬────────┘
         │                    │
         └────────┬───────────┘
                  ▼
┌─────────────────────┐
│  RRF Fusion         │  ← Reciprocal Rank Fusion 融合排序
│  (混合排序)          │
└─────────┬───────────┘
          ▼
┌─────────────────────┐
│  Results             │
│  1. STM32_FOC_Driver │
│  2. BLDC_Controller  │
│  3. PMSM_FOC_STM32   │
│  ...                 │
└─────────────────────┘
          │
          ▼
┌─────────────────────┐
│  Context Assembly   │  ← 将命中的 chunks 拼接为上下文
│                      │
│  返回: 相关工程列表 + │
│  匹配的文档片段 +     │
│  相关性分数          │
└─────────────────────┘
```

### 8.2 嵌入模型选择

| 模型 | 维度 | 大小 | 速度 | 适用场景 |
|------|------|------|------|----------|
| all-MiniLM-L6-v2 | 384 | 80MB | 极快 | **默认推荐**，中文英文均可用 |
| paraphrase-multilingual-MiniLM-L12-v2 | 384 | 420MB | 快 | 多语言混合项目 |
| bge-large-zh-v1.5 | 1024 | 1.3GB | 中 | 中文为主，效果更好 |

### 8.3 分块策略

针对 MD 文档的特性：

```python
CHUNK_CONFIG = {
    "chunk_size": 1000,          # 每块约 1000 字符
    "chunk_overlap": 200,        # 重叠 200 字符，避免切断上下文
    "separators": [
        "\n## ",                 # 优先按二级标题分
        "\n### ",                # 其次三级标题
        "\n#### ",               # 再次四级标题
        "\n\n",                  # 双换行（段落边界）
        "\n",                    # 单换行
        "。",                    # 中文句号
        ". ",                    # 英文句号
    ]
}
```

---

## 9. API 设计

### 9.1 REST API 端点

```
Base URL: http://127.0.0.1:8765/api/v1
```

#### 工程管理

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/projects` | 获取所有工程列表（支持分页、筛选、排序） |
| `GET` | `/projects/{id}` | 获取工程详情 |
| `GET` | `/projects/{id}/doc` | 获取工程的 MD 文档 |
| `GET` | `/projects/{id}/files` | 浏览工程文件结构 |
| `DELETE` | `/projects/{id}` | 删除工程 |
| `POST` | `/projects/{id}/reclassify` | 重新分类 |
| `POST` | `/projects/{id}/redocument` | 重新生成文档 |

#### 搜索

| 方法 | 路径 | 说明 |
|------|------|------|
| `POST` | `/search` | RAG 搜索 |
| `GET` | `/search/suggestions?q=xxx` | 搜索建议/自动补全 |

#### 分类

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/taxonomy` | 获取完整分类树 |
| `GET` | `/taxonomy/{path}` | 获取某分类下的工程列表 |
| `PUT` | `/taxonomy` | 更新/扩展分类树（用户自定义） |

#### 系统

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/system/health` | 健康检查 |
| `GET` | `/system/stats` | 统计信息（工程数量、分类分布等） |
| `GET` | `/system/config` | 获取当前配置 |
| `PUT` | `/system/config` | 更新配置 |
| `GET` | `/system/inbox` | 查看 inbox 目录状态 |

#### WebSocket

| 路径 | 说明 |
|------|------|
| `ws://127.0.0.1:8765/ws` | 实时推送工程处理状态变化 |

### 9.2 请求/响应示例

**搜索请求**:
```json
POST /api/v1/search
{
    "query": "FOC电机控制 STM32",
    "top_k": 10,
    "filters": {
        "category_l1": "embedded",
        "category_l2": "stm32"
    }
}
```

**搜索响应**:
```json
{
    "results": [
        {
            "project": {
                "id": "uuid-1",
                "name": "STM32_FOC_Driver",
                "taxonomy_path": ["embedded", "stm32", "motor-control"]
            },
            "score": 0.92,
            "matched_chunks": [
                {
                    "text": "本工程实现了基于STM32F407的FOC矢量控制...",
                    "section": "概述",
                    "score": 0.92
                }
            ]
        }
    ],
    "total": 5,
    "search_time_ms": 45
}
```

---

## 10. 前端设计

### 10.1 页面结构

```
┌──────────────────────────────────────────────────────────┐
│  DeepClassify                          [搜索栏] [⚙️设置] │
├──────────┬───────────────────────────────────────────────┤
│          │                                               │
│  📊 仪表盘 │        主内容区                               │
│  📂 浏览  │                                               │
│  🔍 搜索  │                                               │
│  ⚙️ 设置  │                                               │
│          │                                               │
│  ─────── │                                               │
│  分类树   │                                               │
│  ├🖥️嵌入式 │                                               │
│  │├STM32  │                                               │
│  ││├电机  │                                               │
│  ││├IoT   │                                               │
│  ├🧠AI/ML│                                               │
│  ├🌐Web  │                                               │
│  └...    │                                               │
│          │                                               │
└──────────┴───────────────────────────────────────────────┘
```

### 10.2 各页面功能

**仪表盘 (Dashboard)**:
- 总工程数、分类分布饼图
- 最近添加的工程（卡片列表）
- 处理中的工程（实时状态）
- 快速搜索入口

**浏览 (Browse)**:
- 左侧分类树 + 右侧工程列表
- 支持按分类层级筛选
- 卡片模式 / 列表模式切换
- 排序：按名称、时间、大小

**搜索 (Search)**:
- 大搜索框居中（类 Google 风格）
- 搜索结果列表，每项显示：
  - 工程名称 + 分类路径 + 匹配片段（高亮关键词）
  - 相关性分数条
- 搜索结果可按分类筛选
- 搜索历史

**工程详情 (ProjectDetail)**:
- 工程名称 + 分类路径面包屑
- 渲染后的 MD 文档
- 右侧：目录导航 (TOC)
- 文件结构折叠树
- 操作按钮：重新分类、删除、打开目录

**设置 (Settings)**:
- LLM 提供商配置（本地/云端）
- 嵌入模型选择
- 分类体系自定义（YAML 编辑器）
- 数据管理（重新索引所有、导出数据）

### 10.3 设计语言

- **配色**: 极简灰白 + 蓝色强调色
- **字体**: 系统原生字体栈 (Inter / SF Pro / PingFang SC)
- **圆角**: 8px 统一圆角
- **阴影**: 轻微阴影，层次分明
- **动画**: 微妙过渡 (150ms ease)
- **暗色模式**: 支持

---

## 11. 目录结构

```
deepClassify/
│
├── ARCHITECTURE.md              # [本文件] 架构设计文档
├── IMPLEMENTATION_PLAN.md       # 实施计划
├── README.md                    # 项目说明
├── CHANGELOG.md                 # 变更日志
├── LICENSE                      # MIT
│
├── config.yaml                  # 主配置文件
├── config.example.yaml          # 配置模板
├── taxonomy.yaml                # 分类体系定义（用户可编辑）
├── pyproject.toml               # 项目元数据 + 依赖（uv 管理）
├── uv.lock                      # 依赖锁文件（自动生成）
├── Makefile                     # 常用命令快捷方式
│
├── src/                         # 后端源码
│   ├── __init__.py
│   ├── main.py                  # 应用入口：启动 API + Watcher
│   │
│   ├── watch_service/           # 5.1 文件监听
│   │   ├── __init__.py
│   │   ├── watcher.py
│   │   ├── validator.py
│   │   └── handler.py
│   │
│   ├── scanner/                 # 5.2 工程扫描
│   │   ├── __init__.py
│   │   ├── file_scanner.py
│   │   ├── language_detector.py
│   │   ├── framework_detector.py
│   │   ├── config_parser.py
│   │   └── fingerprint.py
│   │
│   ├── classifier/              # 5.3 分类引擎 ★
│   │   ├── __init__.py
│   │   ├── taxonomy.py           # 分类体系定义
│   │   ├── orchestrator.py       # 三阶段分类编排
│   │   ├── llm_classifier.py     # ★ AI 主分类器
│   │   ├── rule_prefilter.py     # 规则预筛：提取硬指纹线索
│   │   ├── rule_validator.py     # 规则校验：验证 AI 输出一致性
│   │   └── rules/                # 降级规则库（LLM 不可用时）
│   │       ├── __init__.py
│   │       ├── base.py
│   │       ├── embedded.py
│   │       ├── ai_ml.py
│   │       ├── web.py
│   │       ├── mobile.py
│   │       ├── fpga.py
│   │       └── other.py
│   │
│   ├── documentor/              # 5.4 文档生成
│   │   ├── __init__.py
│   │   ├── generator.py
│   │   ├── summary.py
│   │   └── templates/
│   │       ├── base.md.j2
│   │       ├── embedded.md.j2
│   │       ├── ai_ml.md.j2
│   │       ├── web.md.j2
│   │       └── default.md.j2
│   │
│   ├── rag_engine/              # 5.5 RAG 引擎
│   │   ├── __init__.py
│   │   ├── embedder.py
│   │   ├── chunker.py
│   │   ├── vector_store.py
│   │   ├── retriever.py
│   │   └── indexer.py
│   │
│   ├── storage/                 # 5.6 存储层
│   │   ├── __init__.py
│   │   ├── database.py
│   │   ├── models.py
│   │   └── repository.py
│   │
│   ├── api/                     # 5.7 API 层
│   │   ├── __init__.py
│   │   ├── server.py
│   │   ├── middleware.py
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── projects.py
│   │       ├── search.py
│   │       ├── taxonomy.py
│   │       └── system.py
│   │
│   └── utils/                   # 工具模块
│       ├── __init__.py
│       ├── config.py
│       ├── logging.py
│       ├── event_bus.py
│       └── file_utils.py
│
├── web_ui/                      # 前端源码
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── tailwind.config.js
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── api/client.ts
│       ├── types/index.ts
│       ├── stores/
│       │   ├── projectStore.ts
│       │   └── searchStore.ts
│       ├── hooks/
│       │   ├── useProjects.ts
│       │   ├── useSearch.ts
│       │   └── useWebSocket.ts
│       ├── components/
│       │   ├── Layout.tsx
│       │   ├── Sidebar.tsx
│       │   ├── ProjectCard.tsx
│       │   ├── TaxonomyTree.tsx
│       │   ├── SearchBar.tsx
│       │   ├── MarkdownViewer.tsx
│       │   ├── StatusBadge.tsx
│       │   ├── StatsCard.tsx
│       │   └── LoadingSkeleton.tsx
│       ├── pages/
│       │   ├── Dashboard.tsx
│       │   ├── Browse.tsx
│       │   ├── Search.tsx
│       │   ├── ProjectDetail.tsx
│       │   └── Settings.tsx
│       └── styles/
│           └── globals.css
│
├── data/                        # 运行时数据 (gitignored)
│   ├── .gitkeep
│   ├── inbox/                   # 拖入工程的入口目录
│   ├── projects/                # 归档存储（按分类组织）
│   ├── docs/                    # 生成的 MD 文档（备份）
│   ├── vectordb/                # ChromaDB 持久化目录
│   └── logs/                    # 日志文件
│
├── tests/                       # 测试
│   ├── __init__.py
│   ├── conftest.py              # pytest fixtures
│   ├── unit/
│   │   ├── test_scanner.py
│   │   ├── test_classifier.py
│   │   ├── test_documentor.py
│   │   ├── test_rag.py
│   │   └── test_storage.py
│   ├── integration/
│   │   ├── test_pipeline.py
│   │   └── test_api.py
│   └── fixtures/                # 测试用工程样本
│       ├── sample_stm32_motor/
│       ├── sample_react_app/
│       └── sample_langchain_agent/
│
├── scripts/                     # 工具脚本
│   ├── setup.sh                 # 一键安装
│   ├── start.sh                 # 启动服务
│   ├── export_data.py           # 数据导出
│   └── migrate.py               # 数据迁移
│
└── .github/                     # CI/CD (可选)
    └── workflows/
        └── test.yml
```

---

## 12. 部署与运行

### 12.1 快速开始

```bash
# 0. 安装 uv（如未安装）
# Windows: powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
# macOS/Linux: curl -LsSf https://astral.sh/uv/install.sh | sh

# 1. 克隆/进入项目
cd deepClassify

# 2. 安装后端依赖（uv 自动创建 venv + 锁定依赖）
uv sync

# 3. 安装前端依赖
cd web_ui
npm install

# 4. 初始化（创建 data/ 目录结构、初始化数据库）
cd ..
uv run python scripts/setup.py

# 5. 启动（API + Watcher + 前端开发服务器）
# 终端 1: 后端
uv run python src/main.py

# 终端 2: 前端
cd web_ui && npm run dev

# 6. 打开浏览器
# http://localhost:5173
```

### 12.2 使用方式

```
1. 将工程文件夹拖入 deepClassify/data/inbox/
2. 等待数秒（自动处理，仪表盘可见实时状态）
3. 处理完成后，工程出现在浏览页面
4. 在搜索页输入自然语言描述，检索相关工程
```

### 12.3 系统要求

- **OS**: Windows 10+ / macOS 12+ / Linux (Ubuntu 20.04+)
- **Python**: 3.12+（推荐通过 uv 管理）
- **uv**: 最新版（Python 包管理）
- **Node.js**: 18+
- **Ollama**: 最新版（AI 分类核心，可选但推荐）
- **RAM**: 最少 4GB（嵌入模型约 500MB，LLM 推理额外需要 2-4GB）
- **磁盘**: 取决于工程数量，平均每个工程 ~5MB（文档 + 向量）

---

## 附录 A: 事件总线设计

```python
# 内部事件类型
EVENTS = {
    # 工程生命周期
    "project.detected":      "新工程被检测到",
    "project.scan_start":    "开始扫描",
    "project.scan_done":     "扫描完成",
    "project.classify_start":"开始分类",
    "project.classify_done": "分类完成",
    "project.doc_start":     "开始生成文档",
    "project.doc_done":      "文档生成完成",
    "project.index_start":   "开始建立索引",
    "project.index_done":    "索引建立完成",
    "project.ready":         "工程处理完成",
    "project.error":         "处理出错",

    # 系统事件
    "system.startup":        "系统启动",
    "system.shutdown":       "系统关闭",
    "config.updated":        "配置更新",
}
```

## 附录 B: 安全考虑

1. **代码不离开本机**: LLM 分析仅在用户配置的本地模型 (Ollama) 下进行，或明确选择云端 API
2. **文件系统隔离**: Watcher 仅监听 inbox/，不会访问系统敏感目录
3. **API 仅监听 127.0.0.1**: 不接受外部网络请求
4. **输入验证**: 路径遍历防护，防止目录穿越攻击
5. **数据备份**: 文档和索引可随时通过删除 data/ 目录重建

---

*架构版本: v1.0 | 最后更新: 2025-06-21 | 作者: DeepClassify Team*
