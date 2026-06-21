# DeepClassify — 实施计划

> **总工期估算**: 6–8 周（单人全职）| 阶段可并行以压缩时间

---

## 阶段总览

```
Phase 1        Phase 2         Phase 3         Phase 4         Phase 5
[Foundation]   [Core Pipeline]  [RAG & Search]  [Web UI]       [Polish & Ship]
   1.5周           2周             1.5周           2周             1周
    │              │               │               │              │
    ▼              ▼               ▼               ▼              ▼
 ┌──────┐     ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────┐
 │骨架   │────▶│能跑通整条 │───▶│能搜索     │───▶│有界面     │───▶│可交付 │
 │搭好   │     │处理链路   │    │能检索     │    │能交互     │    │给用户 │
 └──────┘     └──────────┘    └──────────┘    └──────────┘    └──────┘
```

---

## Phase 1: Foundation（基础骨架）— 1.5 周

**目标**: 搭好项目骨架，测试驱动的基础设施跑通。

### T1.1 项目初始化 (0.5天)

- [ ] 使用 `uv init` 创建 Python 项目 (`pyproject.toml` + `uv.lock`)
- [ ] 配置 uv 依赖：`uv add fastapi uvicorn sqlalchemy watchdog pyyaml chromadb sentence-transformers jinja2`
- [ ] 创建前端项目 (`npm create vite`, 安装依赖)
- [ ] 配置开发环境 (linter: ruff, formatter: ruff format, pre-commit hooks)
- [ ] 创建 `config.yaml` 和配置加载模块 (`src/utils/config.py`)
- [ ] 创建日志模块 (`src/utils/logging.py`)
- [ ] 创建 `Makefile` (常用命令: `make install`→`uv sync`, `make dev`, `make test`)

### T1.2 数据层 (1天)

- [ ] 定义 SQLAlchemy 数据模型 (`src/storage/models.py`)
  - `Project`, `ProjectMetadata`, `Classification`, `Document`, `SearchChunk`, `Tag`
- [ ] 实现数据库初始化 + 连接管理 (`src/storage/database.py`)
- [ ] 实现 Repository 层 CRUD 封装 (`src/storage/repository.py`)
- [ ] 编写数据层单元测试
- [ ] 实现 `scripts/setup.py`（一键初始化 data/ 目录 + 数据库）

### T1.3 事件总线 (0.5天)

- [ ] 实现轻量级内部 Event Bus (`src/utils/event_bus.py`)
  - `emit(event_type, data)`
  - `subscribe(event_type, callback)`
  - 异步支持 (asyncio)
- [ ] 事件总线单元测试

### T1.4 文件监听服务 (1天)

- [ ] 实现 Watcher (`src/watch_service/watcher.py`)
  - 基于 watchdog 的目录监听
  - 防抖机制（10 秒无变化后触发）
- [ ] 实现 Validator (`src/watch_service/validator.py`)
  - 判断目录是否为有效代码工程（≥3 源文件 或 含项目配置文件）
- [ ] 实现 Handler (`src/watch_service/handler.py`)
  - 接收检测事件 → 发布 `project.detected` 到 Event Bus
- [ ] Watcher 集成测试（用 fixtures 模拟拖入）

### T1.5 FastAPI 骨架 (1天)

- [ ] 创建 FastAPI 应用 (`src/api/server.py`)
  - CORS 中间件
  - WebSocket 端点 (`/ws`)
  - 生命周期管理 (startup: 启动 Watcher, shutdown: 清理)
- [ ] 健康检查路由 (`/api/v1/system/health`)
- [ ] API 自动文档确认 (Swagger UI at `/docs`)
- [ ] WebSocket 实时推送测试

### T1.6 前端骨架 (1天)

- [ ] React + Vite + TypeScript + Tailwind 工程搭建
- [ ] 页面路由 (react-router-dom)
- [ ] 主布局组件 (`Layout`, `Sidebar`)
- [ ] API 客户端封装 (`api/client.ts`)
- [ ] WebSocket Hook (`useWebSocket.ts`)
- [ ] 五个空页面占位 (Dashboard, Browse, Search, ProjectDetail, Settings)

### Phase 1 验收标准

```
✅ python src/main.py 启动无报错
✅ 拖入 fixtures 测试工程 → 日志显示 "project.detected"
✅ GET /api/v1/system/health 返回 {"status": "ok"}
✅ WebSocket 能连接并收到消息
✅ 前端能启动并显示布局骨架
```

---

## Phase 2: Core Pipeline（核心处理链路）— 2 周

**目标**: 端到端跑通：拖入工程 → 扫描 → 分类 → 生成文档 → 归档。

### T2.1 工程扫描器 (2天)

- [ ] 文件遍历与统计 (`file_scanner.py`)
- [ ] 编程语言检测 (`language_detector.py`)
  - 扩展名映射 + 文件内容特征（shebang, 关键字密度）
- [ ] 框架检测 (`framework_detector.py`)
  - 实现规则表（至少覆盖 STM32, Zynq, Arduino, ESP32, React, Vue, FastAPI, LangChain）
- [ ] 配置文件解析 (`config_parser.py`)
  - `package.json` → dependencies, scripts
  - `CMakeLists.txt` → project name, targets
  - `Makefile` → targets
  - `requirements.txt` / `pyproject.toml` → Python 依赖
  - `.ioc` (STM32 CubeMX) → MCU 型号
- [ ] 工程指纹聚合 (`fingerprint.py`)
- [ ] 扫描器单元测试（用 fixtures）

### T2.2 分类引擎 — AI 主导 + 规则辅助 (2.5天)

**核心思路**: LLM 作为主分类器自主判断工程类型，规则做预筛+校验。

- [ ] 分类体系定义 (`taxonomy.py`)
  - 加载 `taxonomy.yaml`
  - 支持 LLM 动态扩展新子类（AI 可创建分类树中不存在的新类别）
  - 树结构查询（父子关系、路径验证）
- [ ] 规则预筛器 (`rule_prefilter.py`)
  - 提取硬指纹线索（`.ioc`→可能 STM32，`package.json`→可能 Web/Node）
  - 输出 `clues` 对象作为 LLM 的参考输入
  - 不做最终分类决策，只收集信号
- [ ] ★ AI 分类器 (`llm_classifier.py`) — Phase 2 重点
  - Ollama 集成（本地 llama3.1+）
  - Prompt 设计：输入指纹 + 源码片段 → LLM 自主输出分类路径
  - 结构化输出解析（JSON schema 约束）
  - 支持 LLM 创建新的子类别
  - 输出含 reasoning 字段（可解释）
- [ ] 规则校验器 (`rule_validator.py`)
  - 检查 AI 输出与硬指纹是否一致
  - 矛盾时降低置信度并标记 warning
- [ ] 降级规则库 (`rules/`) — LLM 不可用时兜底
  - 保留基础规则：STM32/Arduino/ESP32/Zynq/React/LangChain 常见类型
  - 规则基类 (`rules/base.py`)
  - 分类编排器 (`orchestrator.py`)：三阶段流程（预筛→AI分类→校验）
- [ ] 规则库 + AI 分类器单元测试（用 fixtures，每种类型至少一个测试）

### T2.3 文档生成器 (2天)

- [ ] Jinja2 模板系统搭建
- [ ] 通用模板 (`base.md.j2`)
  - 工程名称、概述、分类路径
  - 技术栈总结
  - 文件结构树（自动生成）
  - 依赖列表
  - 统计信息
- [ ] 类型专用模板
  - `embedded.md.j2`: 增加 MCU 型号、外设配置、引脚定义
  - `ai_ml.md.j2`: 增加模型信息、训练数据、推理接口
  - `web.md.j2`: 增加路由列表、API 端点、前端框架
  - `default.md.j2`: 通用兜底
- [ ] 摘要生成器 (`summary.py`)
  - 提取 README 首段（如存在）
  - 从关键文件提取一句话描述
  - 基于关键词生成简短概述
- [ ] 文档生成主逻辑 (`generator.py`)
  - 选择模板 → 渲染 → 存储
  - 文档写入 `data/docs/{project_id}.md`
- [ ] 文档生成器单元测试

### T2.4 处理管道串联 (1.5天)

- [ ] Pipeline Orchestrator（在 Event Bus 之上串联各阶段）
  ```python
  async def handle_new_project(project_path):
      fingerprint = await scanner.scan(project_path)       # 1. 扫描
      classification = await classifier.classify(fp)       # 2. 分类
      doc = await documentor.generate(fp, classification)  # 3. 生成文档
      await storage.save(project, fp, classification, doc) # 4. 持久化
      await move_to_archive(project_path, classification)  # 5. 归档到 projects/
      await event_bus.emit("project.ready", {...})         # 6. 通知前端
  ```
- [ ] 状态机实现（detected → scanning → classifying → documenting → ready）
- [ ] 错误处理 + 重试逻辑
- [ ] 归档逻辑（将工程从 inbox/ 移动到 projects/{l1}/{l2}/{l3}/）

### T2.5 项目管理 API (1天)

- [ ] `GET /api/v1/projects` — 列表 + 分页 + 筛选
- [ ] `GET /api/v1/projects/{id}` — 详情
- [ ] `GET /api/v1/projects/{id}/doc` — 获取 MD 文档
- [ ] `DELETE /api/v1/projects/{id}` — 删除
- [ ] `POST /api/v1/projects/{id}/reclassify` — 重新分类
- [ ] `GET /api/v1/taxonomy` — 获取分类树
- [ ] `GET /api/v1/system/stats` — 统计信息

### Phase 2 验收标准

```
✅ 拖入 fixture 工程 → 自动完成扫描、分类、文档生成
✅ 工程文件从 inbox/ 移动到 projects/{l1}/{l2}/{l3}/
✅ MD 文档生成在 data/docs/ 且内容正确
✅ API 能查到工程列表、详情、文档
✅ 拖入至少 5 个不同类型的 fixture → 全部分类正确
```

---

## Phase 3: RAG & Search（检索系统）— 1.5 周

**目标**: 能够用自然语言搜索工程。

### T3.1 嵌入服务 (1.5天)

- [ ] 嵌入模型加载器 (`rag_engine/embedder.py`)
  - sentence-transformers 封装
  - 模型缓存（首次下载后本地复用）
  - 批量嵌入接口
- [ ] 嵌入服务单元测试

### T3.2 文档分块 (1天)

- [ ] 分块器 (`rag_engine/chunker.py`)
  - 按 MD 标题层级分块
  - 可配置的 chunk_size / chunk_overlap
  - 每块附加元数据 (project_id, section_title)
- [ ] 分块器单元测试（中文/英文/混合文档）

### T3.3 向量存储 (1天)

- [ ] ChromaDB 封装 (`rag_engine/vector_store.py`)
  - 初始化/连接（持久化到 `data/vectordb/`）
  - 创建/获取 collection
  - 添加文档（带元数据）
  - 相似度搜索
  - 按 project_id 删除
- [ ] 向量存储集成测试

### T3.4 检索引擎 (1.5天)

- [ ] 混合检索器 (`rag_engine/retriever.py`)
  - 语义搜索（ChromaDB cosine similarity）
  - 关键词搜索（SQLite FTS5 全文索引）
  - RRF (Reciprocal Rank Fusion) 融合
- [ ] 搜索 API (`api/routes/search.py`)
  - `POST /api/v1/search` — 主搜索接口
  - `GET /api/v1/search/suggestions` — 搜索建议
- [ ] 搜索质量测试（用 fixtures）

### T3.5 索引管理 (1天)

- [ ] 索引器 (`rag_engine/indexer.py`)
  - 新增工程 → 自动索引
  - 删除工程 → 自动清理索引
  - 重建全部索引（`POST /api/v1/system/reindex`）
- [ ] 索引管道串联到主流程
  - 在 Phase 2 管道末尾增加索引步骤

### T3.6 SQLite FTS5 (0.5天)

- [ ] 在 `search_chunks` 表启用 FTS5 全文索引
- [ ] 关键词搜索实现（中文分词用 jieba 或 simple tokenizer）

### Phase 3 验收标准

```
✅ 工程文档自动向量化并存入 ChromaDB
✅ POST /api/v1/search {"query": "电机控制"} 返回相关 STM32 工程
✅ 搜索结果包含匹配片段 + 相关性分数
✅ 删除工程后对应的向量也清除
✅ 重建索引功能正常
```

---

## Phase 4: Web UI（前端界面）— 2 周

**目标**: 完整的用户界面，干净美观。

### T4.1 仪表盘页面 (1.5天)

- [ ] 统计卡片组件 (`StatsCard.tsx`)
  - 总工程数、今日新增、分类覆盖、索引状态
- [ ] 分类分布图（recharts 饼图/柱状图）
- [ ] 最近添加的工程列表
- [ ] 处理状态实时更新（WebSocket）

### T4.2 浏览页面 (2天)

- [ ] 分类树组件 (`TaxonomyTree.tsx`)
  - 递归渲染三层分类树
  - 展开/折叠
  - 点击筛选
  - 每个节点显示工程数量
- [ ] 工程卡片组件 (`ProjectCard.tsx`)
  - 名称、分类路径、语言标签、时间
- [ ] 工程列表视图
  - 卡片/列表模式切换
  - 排序（名称/时间/大小）
  - 搜索框（前端过滤）

### T4.3 搜索页面 (1.5天)

- [ ] 搜索栏组件 (`SearchBar.tsx`)
  - 大搜索框（类 Google 风格）
  - 分类筛选下拉
  - 防抖输入 (300ms)
- [ ] 搜索结果列表
  - 工程名称 + 分类面包屑
  - 匹配片段高亮（关键词 + 语义匹配区域）
  - 相关性分数条
- [ ] 空状态 / 加载状态 / 错误状态
- [ ] 搜索历史（localStorage）

### T4.4 工程详情页面 (1.5天)

- [ ] 面包屑导航（首页 > 分类 > 工程名）
- [ ] Markdown 渲染组件 (`MarkdownViewer.tsx`)
  - react-markdown + remark-gfm
  - 代码语法高亮 (prism.js)
  - 响应式排版
- [ ] 右侧目录导航 (TOC)
  - 自动从 MD 标题生成
  - 点击跳转
  - 滚动高亮当前位置
- [ ] 文件结构折叠树
  - 调用 `/projects/{id}/files` 获取结构
- [ ] 操作按钮组
  - 重新分类
  - 重新生成文档
  - 在文件管理器中打开
  - 删除（带确认弹窗）

### T4.5 设置页面 (1天)

- [ ] 配置表单
  - LLM 提供商选择（本地 Ollama / Claude API）
  - 嵌入模型选择
  - 监听目录路径
- [ ] 分类体系编辑器
  - YAML 文本编辑器（textarea + 语法提示）
  - 保存后校验格式
- [ ] 数据管理
  - 重建所有索引按钮
  - 导出数据按钮
  - 清空数据按钮（危险操作，二次确认）

### T4.6 UI 打磨 (1.5天)

- [ ] Loading Skeleton 组件
- [ ] Toast 通知系统
- [ ] 暗色模式切换
- [ ] 响应式布局（最小支持 1024px 宽）
- [ ] 过渡动画 (framer-motion 或 CSS transition)
- [ ] 键盘快捷键 (Ctrl+K 聚焦搜索)
- [ ] 空状态插画

### Phase 4 验收标准

```
✅ 仪表盘显示正确的统计数据
✅ 分类树可以浏览和筛选
✅ 搜索能返回结果并高亮匹配片段
✅ 工程详情正确渲染 MD 文档
✅ 设置页面能修改配置并生效
✅ UI 在 1024px-2560px 宽度下正常显示
✅ 暗色模式正常
```

---

## Phase 5: Polish & Ship（打磨与交付）— 1 周

**目标**: 稳定、可交付的 v1.0。

### T5.1 LLM 增强与精细调优 (1.5天)

- [ ] LLM 分类器精细化 (`classifier/llm_classifier.py`)
  - Prompt 调优：针对嵌入式和 Agent 工程的专用 prompt 变体
  - Few-shot 示例注入：将历史正确分类作为示例
  - 支持多 LLM 提供商切换（Ollama 本地 / Claude API 云端）
- [ ] LLM 摘要增强
  - 读取关键源文件（main.c, app.py 等）→ LLM 生成更精准的工程概述
  - 支持中英文摘要
- [ ] AI 分类准确率统计面板（设置页可查看）

### T5.2 错误处理与健壮性 (1天)

- [ ] 全局异常处理中间件
- [ ] 大工程处理优化（> 10GB, > 10000 文件）
  - 采样分析（只读前 N 层 + 关键文件）
  - 超时保护
- [ ] 损坏/空目录处理
- [ ] 磁盘空间检查
- [ ] 优雅关闭（取消进行中的任务）

### T5.3 测试完善 (1天)

- [ ] 端到端测试（pytest + fixtures）
  - 拖入 → 等待处理 → API 验证 → 搜索验证
- [ ] API 集成测试
- [ ] 前端组件测试（vitest + testing-library）
- [ ] 边界情况覆盖
  - 空工程
  - 超大工程
  - 二进制文件为主的工程
  - 嵌套工程
  - 同名工程冲突

### T5.4 文档与打包 (1天)

- [ ] 用户 README 撰写
  - 安装步骤
  - 使用指南
  - 常见问题
  - 配置说明
- [ ] 开发者文档
  - 如何添加新的分类规则
  - 如何添加新的文档模板
  - 如何扩展分类树
- [ ] 打包脚本
  - `scripts/start.sh` — 一键启动
  - Windows `.bat` 启动脚本
- [ ] 发布检查清单

### T5.5 性能优化 (0.5天)

- [ ] 嵌入模型 lazy loading
- [ ] 数据库查询优化（N+1 问题）
- [ ] 前端 bundle 分析 + Tree shaking
- [ ] API 响应分页（大量工程时）

### Phase 5 验收标准

```
✅ 所有测试通过
✅ 端到端流程无报错
✅ AI 分类正常工作（Ollama 本地运行）
✅ LLM 不可用时降级为规则模式，不影响基本使用
✅ README 可以让新用户不看源码就能用起来
✅ 打包后可在另一台电脑上部署运行（uv sync + npm install）
```

---

## 测试策略

### 测试级别

| 级别 | 覆盖范围 | 工具 | 运行频率 |
|------|----------|------|----------|
| **单元测试** | 所有 Python 模块 | pytest | 每次 commit |
| **集成测试** | API + DB + ChromaDB | pytest + httpx | 每次 push |
| **端到端测试** | 完整处理管道 | pytest + fixtures | 每次 release |
| **前端测试** | 关键组件 | vitest | 每次 commit |

### 测试 Fixtures 规划

```
tests/fixtures/
├── sample_stm32_motor/        # 模拟 STM32 电机控制工程
│   ├── sample.ioc
│   ├── Core/Src/main.c        # 含 FOC, PWM 等关键词
│   ├── Drivers/STM32F4xx_HAL_Driver/
│   └── CMakeLists.txt
│
├── sample_langchain_agent/    # 模拟 LangChain Agent 工程
│   ├── pyproject.toml          # 依赖 langchain, langchain-core
│   ├── src/agent.py            # 含 Agent, Tool, LLM 等关键词
│   └── README.md
│
├── sample_react_app/          # 模拟 React 前端工程
│   ├── package.json            # 依赖 react, vite
│   ├── src/App.tsx
│   └── vite.config.ts
│
├── sample_zynq_hls/           # 模拟 Zynq HLS 工程
│   ├── project.xpr
│   ├── src/top.cpp             # 含 HLS pragma
│   └── script.tcl
│
└── sample_unknown/            # 模拟无法分类的工程
    └── random_scripts/
        ├── foo.sh
        └── bar.py
```

---

## 风险与应对

| 风险 | 概率 | 影响 | 应对策略 |
|------|------|------|----------|
| ChromaDB 在 Windows 上兼容性问题 | 中 | 高 | 备选方案：FAISS + 自管向量索引 |
| 大型工程扫描时间过长 | 高 | 中 | 实行采样分析 + 进度反馈 |
| 中文嵌入效果不佳 | 中 | 中 | 支持切换 bge-large-zh 模型 |
| 规则覆盖不足，分类准确率低 | 高 | 中 | **AI 主导分类** + 用户可手动修正分类 |
| 前端打包与后端通信跨域问题 | 低 | 低 | 开发时 Vite proxy，生产时 FastAPI 静态文件服务 |
| Ollama 不可用 / 模型质量差 | 中 | 高 | 降级到纯规则模式兜底；支持切换 Claude API |

---

## 里程碑时间线

```
Week 1         Week 2         Week 3         Week 4         Week 5         Week 6
├──────────────┼──────────────┼──────────────┼──────────────┼──────────────┤
│              │              │              │              │              │
│ ██ P1 基础   │              │              │              │              │
│             │ ████████ P2  │              │              │              │
│             │  核心管道     │████████ P3   │              │              │
│             │              │  RAG 检索     │████████ P4   │              │
│             │              │              │  前端界面     │██ P5 打磨    │
│              │              │              │              │              │
│ M1: 骨架     │ M2: 管道     │ M3: 搜索     │ M4: UI       │ M5: v1.0    │
│   可运行      │   端到端     │   可用       │   可用       │   发布      │
└──────────────┴──────────────┴──────────────┴──────────────┴──────────────┘
```

---

## 每日开发流程建议

```
上午 (3h)              下午 (3h)              晚上 (1h)
┌──────────┐          ┌──────────┐           ┌──────────┐
│ 写代码    │          │ 写代码    │           │ 写测试    │
│ 实现功能  │          │ 继续实现  │           │ Review   │
└──────────┘          └──────────┘           └──────────┘
     │                     │                      │
     └─────────────────────┴──────────────────────┘
                           │
                    每完成一个 Task → git commit
                    每天结束 → 更新进度
```

---

## 下一步行动

已确认的关键决策：

1. ✅ **技术选型**: Python + FastAPI + React + ChromaDB + SQLite
2. ✅ **包管理**: uv（Astral）替代 pip + venv
3. ✅ **分类策略**: **AI 主导** — LLM 自主判断顶层分类（嵌入式 / Agent / FPGA / Web…），规则仅做预筛 + 校验
4. ✅ **LLM**: 本地 Ollama 为主力，支持 Claude API 作为高质量备选，LLM 不可用时降级规则模式

> **是否现在开始 Phase 1 的代码实现？**

---

*计划版本: v1.0 | 最后更新: 2025-06-21*
