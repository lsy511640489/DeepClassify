# DeepClassify — 本地代码工程管理 Agent

> 拖入工程 → 自动扫描 → AI 分类 → 生成文档 → 语义搜索 → AI 对话
> 全程本地运行，代码不离开你的机器。

[English](README.en.md) | [日本語](README.ja.md) | **中文**

---

## 目录

- [概述](#概述)
- [快速开始](#快速开始)
- [使用指南](#使用指南)
- [配置说明](#配置说明)
- [AI 分类](#ai-分类可选)
- [AI 聊天](#ai-聊天)
- [分类体系](#分类体系)
- [构建与打包](#构建与打包)
- [常见问题](#常见问题)
- [目录结构](#目录结构)
- [技术栈](#技术栈)

---

## 概述

DeepClassify 是一个**本地优先**的代码工程智能管理 Agent。将工程文件夹拖入指定目录，系统自动完成扫描、分类、文档生成和向量索引，之后可通过自然语言搜索工程库，或通过 AI 聊天直接询问工程细节。

### 核心功能

| 功能 | 描述 |
|------|------|
| 🔍 **自动扫描** | 识别文件结构、语言分布、框架、构建系统、依赖项 |
| 🏷️ **AI 分类** | LLM 读取源码自主判断工程类型，支持三级层次分类 |
| 📝 **文档生成** | 按工程类型生成定制化 Markdown 文档 |
| 🤖 **语义搜索** | 混合检索（向量语义 + 全文关键词），RRF 融合排序 |
| 💬 **AI 聊天** | 流式对话，基于 RAG 检索结果回答工程相关问题 |
| 🖥️ **桌面应用** | 原生 Windows 桌面客户端（Avalonia），含知识图谱可视化 |
| 🌐 **Web 界面** | 浏览器访问，响应式设计，支持暗色模式 |

### 双客户端架构

```
┌─────────────────────────┐   ┌─────────────────────────┐
│  Desktop UI (Avalonia)  │   │  Web UI (React)         │
│  • 原生 Windows 窗口     │   │  • 浏览器访问            │
│  • 知识图谱可视化        │   │  • 暗色模式              │
│  • 内嵌 AI 聊天          │   │  • 力导向知识图谱        │
│  • 粉色主题模式          │   │  • 响应式布局            │
└───────────┬─────────────┘   └───────────┬─────────────┘
            │        HTTP REST + SSE       │
            │    127.0.0.1:8765/api/v1     │
            └──────────────┬───────────────┘
                           │
               ┌───────────▼───────────┐
               │   FastAPI Backend     │
               │   • 事件驱动 Pipeline │
               │   • 三级分类引擎      │
               │   • RAG 混合检索      │
               │   • WebSocket 实时推送│
               └───────────┬───────────┘
                           │
               ┌───────────▼───────────┐
               │  SQLite + ChromaDB    │
               │  + 文件系统           │
               └───────────────────────┘
```

---

## 快速开始

### 环境要求

| 依赖 | 版本 | 说明 |
|------|------|------|
| Python | ≥ 3.12 | 通过 [uv](https://docs.astral.sh/uv/) 管理 |
| uv | 最新版 | Python 包管理器（必需） |
| Node.js | ≥ 18 | Web 前端构建（可选） |
| .NET SDK | 10.0 | 桌面端构建（可选） |
| Ollama | 最新版 | 本地 AI 分类（推荐） |

### 1. 安装 uv

```bash
# Windows PowerShell:
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# macOS / Linux:
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. 安装 Ollama（推荐）

从 [ollama.com](https://ollama.com) 下载安装，拉取模型：

```bash
ollama pull llama3.1
```

> 不安装 Ollama 也能使用全部功能，分类会降级为内置规则模式（覆盖 30+ 种工程类型）。

### 3. 安装项目

```bash
cd deepClassify

# 安装 Python 依赖
uv sync

# 安装 Web 前端依赖（可选）
cd web_ui && npm install && cd ..
```

### 4. 初始化

```bash
uv run python scripts/setup.py
```

### 5. 启动

```bash
# 启动后端
uv run python -m src.main
# → http://127.0.0.1:8765

# 启动 Web 前端（另一个终端，可选）
cd web_ui && npm run dev
# → http://localhost:5173
```

### 6. 打开界面

- **Web UI**: http://localhost:5173
- **Desktop UI**: 参考 [构建与打包](#构建与打包) 编译桌面客户端
- **API 文档**: http://127.0.0.1:8765/docs (FastAPI 自动生成)

---

## 使用指南

### 添加工程

将任意代码工程文件夹放入 `data/inbox/`：

```
data/inbox/MySTM32_Project/    ← 拖到这里
data/inbox/AI_Agent_Demo/      ← 拖到这里
```

系统自动检测（10 秒防抖），然后执行 7 步管道：

```
检测到工程
  → ① 创建数据库记录
  → ② 扫描指纹（文件、语言、框架、依赖、源码采样）
  → ③ AI 分类（预筛 → LLM 自主判断 → 校验）
  → ④ LLM 生成摘要
  → ⑤ 渲染 Markdown 文档（按分类选用模板）
  → ⑥ 导出到 data/projects/{大类}/{子类}/
  → ⑦ 向量索引（ChromaDB + SQLite FTS5）
```

进度通过 WebSocket 实时推送到前端。

### 仪表盘

- 统计卡片（总数 / 已完成 / 处理中 / 分类覆盖度）
- 分类分布饼图（recharts）
- 知识图谱力导向可视化
- 最近工程列表（实时更新）

### 浏览工程

- 左侧文件树，按 `data/projects/` 目录层级浏览
- 右侧 Markdown 文档渲染
- 支持点击工程卡片跳转详情

### 语义搜索

用自然语言搜索工程库：

- `"FOC 电机控制"` → 找到 STM32 电机控制工程
- `"LangChain agent 多智能体"` → 找到 AI Agent 工程
- `"Vivado Zynq HLS"` → 找到 FPGA 工程

结果按混合检索分数排序（语义 + 关键词 RRF 融合），高亮匹配片段。

### 工程详情

- **文档 Tab**: 自动生成的 Markdown 文档，支持在线编辑和下载
- **信息 Tab**: 元数据、分类路径、置信度、判断理由
- **操作**: 重新分类 / 删除工程

### AI 聊天

Desktop UI 内置流式 AI 对话：

- 基于 RAG 检索结果回答工程相关问题
- SSE 流式输出，实时显示思考过程
- 支持 DeepSeek / Ollama / Claude 多 Provider 切换
- 可中途停止生成

### 设置

- **粉色模式**: 主题强调色切换（天空蓝 ←→ 少女粉）
- **LLM 配置**: API Key、模型、Base URL 可视化配置
- **系统状态**: 版本号、向量库 chunk 数、注册事件数
- **数据管理**: 重建全部索引 / 重置向量库

---

## 配置说明

编辑 `config.yaml`：

```yaml
watch:
  inbox_path: "./data/inbox"
  debounce_seconds: 10

classifier:
  llm_provider: "deepseek"       # deepseek | ollama | claude | none
  deepseek_model: "deepseek-chat"
  deepseek_base_url: "https://api.deepseek.com"
  ollama_model: "llama3.1"
  ollama_base_url: "http://localhost:11434"
  claude_model: "claude-fable-5"
  confidence_threshold: 0.6
  use_llm: true

rag:
  embedding_model: "all-MiniLM-L6-v2"
  chunk_size: 1000
  chunk_overlap: 200
  top_k: 10

storage:
  database_url: "sqlite+aiosqlite:///data/database.sqlite"
  projects_root: "./data/projects"
  vectordb_path: "./data/vectordb"

api:
  host: "127.0.0.1"
  port: 8765
```

环境变量覆盖（`DEEPC_` 前缀）：

```bash
export DEEPC_LLM_PROVIDER=claude
export DEEPC_API_PORT=8080
```

API Key 也可在 Desktop UI 设置页面配置，保存到 `data/llm_config.json`。

---

## AI 分类（可选）

### 三级分类架构

```
Stage 1: 规则预筛选 → 提取硬信号线索（.ioc / package.json / CMakeLists.txt…）
    ↓
Stage 2: ★ AI 分类 → LLM 读取关键源码 + 指纹线索，自主判断工程类型
    ↓
Stage 3: 规则校验 → 交叉验证 AI 结果与硬信号，矛盾则降置信度
```

AI 可以创建 `taxonomy.yaml` 中不存在的新子类别。AI 不可用时自动降级为 25+ 条优先级规则。

### 使用 DeepSeek API

```yaml
classifier:
  llm_provider: "deepseek"
  deepseek_model: "deepseek-chat"
```
需要 `DEEPSEEK_API_KEY` 环境变量。

### 使用本地 Ollama

```bash
ollama pull llama3.1
```
默认配置 `llm_provider: "ollama"`，无需额外设置。

### 不使用 AI

```yaml
classifier:
  use_llm: false
```
使用内置规则库（覆盖 STM32 / ESP32 / Arduino / Zynq / React / LangChain 等 30+ 种工程）。

---

## AI 聊天

Desktop UI 内嵌的 ChatView 支持流式 AI 对话（SSE）：

```
用户提问: "foc_motor_ctrl 工程用了哪些外设？"
    │
    ├── RAG 检索相关文档块
    ├── 拼接上下文 Prompt
    └── LLM 流式生成回答（实时显示思考过程）
```

- **多 Provider**: 支持 DeepSeek / Ollama / Claude
- **流式输出**: SSE (Server-Sent Events)，逐 token 渲染
- **思考过程**: 灰色斜体展示 LLM 推理过程
- **可中断**: 随时停止生成

---

## 分类体系

编辑 `taxonomy.yaml` 自定义分类树。预置 9 大类、50+ 子类：

| 大类 | 示例子类 |
|------|----------|
| 🖥️ embedded | STM32 (电机控制/IoT/通信/显示/电源), ESP32, Arduino, Zynq, RISC-V |
| 🧠 ai-ml | Agent (LangChain/Multi-Agent), LLM, 计算机视觉, NLP, 训练管线 |
| 🌐 web | React, Vue, FastAPI, Next.js, Express, 浏览器插件 |
| 📱 mobile | Flutter, React Native, Android, iOS |
| 🎮 fpga | Verilog, VHDL, Vivado, HLS, SystemVerilog |
| ⚙️ system | Linux 内核, 驱动, RTOS, Bootloader |
| 🛠️ tool | CLI, 自动化, DevOps, 数据分析 |
| 📦 library | C/C++, Python, 其他 |
| 📁 other | 待分类 |

---

## 构建与打包

详见 [`BUILD.md`](BUILD.md)。

### Python 后端打包 (PyInstaller)

```bash
pyinstaller --onefile --name backend \
  --add-data "taxonomy.yaml:." \
  --add-data "src/documentor/templates:templates" \
  --hidden-import chromadb \
  --collect-data chromadb \
  --collect-data sentence_transformers \
  src/main.py
```

### Desktop UI 打包 (.NET Publish)

```bash
dotnet publish desktop_ui/DeepClassify.App/DeepClassify.App.csproj \
  -c Release -r win-x64 --self-contained true -o publish/
```

输出: `publish/DeepClassify.App.exe`

---

## 常见问题

### Q: 拖入工程后没有反应？

1. 确认工程在 `data/inbox/` 目录
2. 默认 10 秒防抖，等待 10–15 秒
3. 工程需包含至少 3 个源码文件或项目配置文件
4. 查看终端日志

### Q: 搜索不返回结果？

1. 确保工程状态为"已完成"
2. 设置页点击"重建全部索引"
3. 嵌入模型未加载时，关键词搜索仍可用

### Q: AI 分类不工作？

1. 确认 Ollama 已运行: `ollama list`
2. 或配置 DeepSeek API Key
3. 离线环境设置 `use_llm: false`

### Q: ChromaDB 报错？

```bash
rm -rf data/vectordb/
```
然后在设置页重建全部索引。

### Q: 如何备份数据？

```bash
# 备份
cp -r data/ data_backup_$(date +%Y%m%d)/

# 恢复
cp -r data_backup_20250621/ data/
```

### Q: 如何修改分类体系？

编辑 `taxonomy.yaml`，保存即生效，无需重启。

---

## 目录结构

```
deepClassify/
├── README.md                    # 中文 README（本文件）
├── README.en.md                 # English README
├── README.ja.md                 # 日本語 README
├── LICENSE                      # GPLv3
├── BUILD.md                     # 构建与分发指南
│
├── config.yaml                  # 配置文件
├── taxonomy.yaml                # 分类体系定义（可编辑）
├── pyproject.toml               # Python 项目元数据
├── Makefile                     # 常用命令
│
├── src/                         # Python 后端
│   ├── main.py                  # 入口
│   ├── pipeline.py              # 核心管道编排
│   ├── api/                     # FastAPI 路由 + WebSocket
│   ├── scanner/                 # 工程指纹扫描（50+ 语言, 35+ 框架）
│   ├── classifier/              # 三级分类（AI 主导 + 25 条规则）
│   ├── documentor/              # Jinja2 模板文档生成
│   ├── rag_engine/              # 混合检索（ChromaDB + FTS5 + RRF）
│   ├── storage/                 # SQLAlchemy ORM + SQLite
│   ├── watch_service/           # 文件系统监听
│   └── utils/                   # 配置 / 日志 / 事件总线
│
├── desktop_ui/                  # Desktop UI（Avalonia .NET 10）
│   └── DeepClassify.App/
│       ├── Views/               # AXAML 页面（6 个）
│       ├── ViewModels/          # MVVM ViewModel（8 个）
│       ├── Services/            # ApiClient + ThemeService
│       └── Models/              # DTO 记录类型
│
├── web_ui/                      # Web UI（React 19 + Vite 8）
│   └── src/
│       ├── pages/               # 5 个路由页面
│       ├── components/          # Layout / Sidebar / KnowledgeGraph
│       ├── stores/              # Zustand 状态管理
│       └── hooks/               # useWebSocket
│
├── design-assets/               # 设计资产与复用指南
│   ├── README.md                # 设计资产复用文档
│   └── BLOG.md                  # 技术博客
│
├── docs/                        # 设计文档
│   ├── ARCHITECTURE.md          # 完整架构文档
│   ├── RAG.md                   # RAG 系统设计
│   └── EMBEDDING_MODEL.md       # 嵌入模型指南
│
├── scripts/                     # 构建与初始化脚本
├── tests/                       # 测试
│
├── data/                        # 运行时数据
│   ├── inbox/                   # → 拖入工程的位置
│   ├── projects/                # 归档（按分类组织）
│   ├── vectordb/                # ChromaDB 向量库
│   ├── logs/                    # 日志
│   └── database.sqlite          # 工程元数据
│
└── images/                      # 截图
```

---

## 技术栈

| 层 | 技术 | 说明 |
|------|------|------|
| **Desktop UI** | Avalonia 12 + .NET 10 + CommunityToolkit.Mvvm | 原生桌面客户端，MVVM 架构 |
| **Web UI** | React 19 + TypeScript 6 + Vite 8 + Tailwind 4 + Zustand | 响应式 Web 界面 |
| **Backend** | Python 3.12+ / FastAPI / SQLAlchemy / aiosqlite | 异步 REST API |
| **Vector DB** | ChromaDB + SQLite FTS5 | 混合语义 + 关键词检索 |
| **Embedding** | sentence-transformers (all-MiniLM-L6-v2) | 384 维，离线运行，~80MB |
| **LLM** | DeepSeek / Ollama / Claude 三 Provider | 可切换，AI 分类 + 聊天 |
| **Doc Gen** | Jinja2 | 按工程类型定制模板 |
| **Watch** | watchdog | 文件系统监听 + 去抖 |
| **Packaging** | PyInstaller / .NET Publish | 后端单文件 exe / 桌面自包含发布 |

---

## 常用命令

```bash
make install      # uv sync 安装依赖
make setup        # 初始化 data/ 和数据库
make start        # 启动后端
make start-ui     # 启动 Web 前端
make dev          # 同时启动前后端
make test         # 运行测试
make lint         # 代码检查
make clean        # 清理缓存
```

---

*DeepClassify v0.1.0 — 本地代码工程，智能管理 · GPLv3 License*
