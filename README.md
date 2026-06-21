# DeepClassify — 本地代码工程管理 Agent

> 拖入工程 → 自动分类 → 生成文档 → 语义搜索

DeepClassify 是一个**本地优先**的代码工程智能管家。你只需将工程文件夹拖入指定目录，系统便会自动完成扫描、分类、文档生成和索引，之后可以通过自然语言随时检索你的工程库。

---

## 目录

- [快速开始](#快速开始)
- [使用指南](#使用指南)
- [配置说明](#配置说明)
- [AI 分类](#ai-分类可选)
- [常见问题](#常见问题)
- [目录结构](#目录结构)

---

## 快速开始

### 环境要求

| 依赖 | 版本 | 说明 |
|------|------|------|
| Python | ≥ 3.12 | 通过 [uv](https://docs.astral.sh/uv/) 管理 |
| uv | 最新版 | Python 包管理器（必需） |
| Node.js | ≥ 18 | 前端构建 |
| Ollama | 最新版 | AI 分类（推荐安装） |

### 1. 安装 uv

```bash
# Windows PowerShell:
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# macOS / Linux:
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. 安装 Ollama（AI 分类引擎，可选但推荐）

从 [ollama.com](https://ollama.com) 下载安装，然后拉取模型：

```bash
ollama pull llama3.1
```

> 不安装 Ollama 也能使用全部功能，分类会降级为内置规则模式。

### 3. 安装项目

```bash
# 进入项目目录
cd deepClassify

# 安装 Python 依赖（uv 自动创建虚拟环境）
uv sync

# 安装前端依赖
cd web_ui
npm install
cd ..
```

### 4. 初始化

```bash
uv run python scripts/setup.py
```

这会创建 `data/` 目录结构并初始化 SQLite 数据库。

### 5. 启动

**启动后端**（终端 1）：

```bash
uv run python -m src.main
# 输出: Uvicorn running on http://127.0.0.1:8765
```

**启动前端**（终端 2）：

```bash
cd web_ui
npm run dev
# 输出: http://localhost:5173
```

### 6. 打开浏览器

访问 **http://localhost:5173** 即可看到仪表盘。

---

## 使用指南

### 拖入工程

将任意代码工程文件夹放入 `data/inbox/` 目录：

```
data/inbox/MySTM32_Project/    ← 拖到这里
data/inbox/AI_Agent_Demo/      ← 拖到这里
```

系统会自动检测（约 10 秒防抖），然后按顺序执行：

```
检测到工程
  → 扫描   (文件、语言、框架、依赖)
  → 分类   (AI 判断工程类型 + 层次)
  → 生成   (Markdown 文档)
  → 索引   (全文检索)
  → 归档   (移动到 data/projects/)
```

处理完成后，工程会出现在仪表盘和浏览页面中。

### 仪表盘

- 查看总工程数、已完成数、处理中数、分类覆盖度
- 分类分布饼图
- 最近工程列表（实时更新）

### 浏览工程

- 左侧分类树按层级浏览：嵌入式 → STM32 → 电机控制
- 点击任一分类节点筛选
- 支持关键词搜索

### 搜索工程

在搜索页用自然语言描述你想找的工程：

- `"FOC 电机控制"` → 找到 STM32 电机控制工程
- `"AI agent langchain"` → 找到 LangChain Agent 工程
- `"Vivado Zynq FPGA"` → 找到 FPGA 工程

搜索结果会显示匹配分数、匹配片段（高亮关键词）和搜索来源。

### 查看工程详情

点击任意工程卡片进入详情页：

- **文档 Tab**: 自动生成的 Markdown 工程说明（技术栈、文件结构、构建指令等）
- **详情 Tab**: 原始路径、创建时间、分类方法等元信息
- **操作**: 重新分类 / 删除工程

### 设置

- **暗色模式**: 切换深色/浅色主题
- **系统状态**: 查看版本、向量库 chunk 数、注册事件数
- **重建索引**: 重新索引所有工程（嵌入模型可用时同时建立语义索引）

---

## 配置说明

编辑 `config.yaml` 自定义行为：

```yaml
# 监听目录（拖入工程的位置）
watch:
  inbox_path: "./data/inbox"
  debounce_seconds: 10          # 文件夹静置多久后开始处理

# AI 分类设置
classifier:
  llm_provider: "ollama"        # ollama | claude | none
  ollama_model: "llama3.1"      # 本地模型名
  use_llm: true                 # 关闭则纯规则分类

# 搜索设置
rag:
  embedding_model: "all-MiniLM-L6-v2"  # 嵌入模型
  chunk_size: 1000                     # 分块大小
  top_k: 10                            # 返回结果数

# 存储路径
storage:
  database_url: "sqlite+aiosqlite:///data/database.sqlite"
  projects_root: "./data/projects"
  vectordb_path: "./data/vectordb"
```

环境变量覆盖（`DEEPC_` 前缀）：

```bash
export DEEPC_LLM_PROVIDER=claude
export DEEPC_API_PORT=8080
```

---

## AI 分类（可选）

### 使用本地 Ollama（推荐）

1. 安装 [Ollama](https://ollama.com)
2. 拉取模型: `ollama pull llama3.1`
3. 确保 Ollama 在后台运行
4. 默认配置已启用 `llm_provider: "ollama"`

AI 分类的三阶段流程：

```
预筛: 提取硬指纹（.ioc、package.json…）→ 线索
  ↓
AI判断: LLM 读取关键源码 → 自主判断工程类型
  ↓
校验: 硬指纹 vs AI输出一致性检查
```

AI 可以创建分类树中不存在的新类别。如果 AI 判断与硬指纹矛盾，会降低置信度并记录冲突原因。

### 使用 Claude API

```yaml
classifier:
  llm_provider: "claude"
  claude_model: "claude-fable-5"
```

需要设置 `ANTHROPIC_API_KEY` 环境变量。

### 不使用 AI

```yaml
classifier:
  use_llm: false
```

此时使用内置规则库分类（覆盖 STM32 / ESP32 / Arduino / Zynq / React / LangChain 等 30+ 种常见工程类型）。

---

## 分类体系

系统预置了 8 大类、50+ 子类：

| 大类 | 示例子类 |
|------|----------|
| 🖥️ embedded | STM32 (电机控制/IoT/通信), ESP32, Arduino, Zynq |
| 🧠 ai-ml | Agent (LangChain/CrewAI), LLM, PyTorch, 训练管线 |
| 🌐 web | React, Vue, FastAPI, Next.js, Express |
| 📱 mobile | Flutter, React Native, Android |
| 🎮 fpga | Verilog, VHDL, Vivado, HLS |
| ⚙️ system | Linux 内核, 驱动, RTOS, Bootloader |
| 🛠️ tool | CLI工具, 自动化, DevOps |
| 📦 library | C/C++, Python, 其他 |

编辑 `taxonomy.yaml` 可以添加自定义分类。AI 在分类时也可以创建新类别。

---

## 常见问题

### Q: 拖入工程后没有反应？

1. 确认工程是放入 `data/inbox/` 而不是其他目录
2. 默认有 10 秒防抖，等待 10-15 秒
3. 检查工程是否有效（至少 3 个源码文件 或 包含项目配置文件如 CMakeLists.txt / package.json 等）
4. 查看终端日志

### Q: 搜索不返回结果？

1. 确保工程已处理完成（状态显示"已完成"）
2. 在设置页点击"重建全部索引"
3. 如果嵌入模型未加载（网络不通），搜索仍可使用关键词匹配

### Q: AI 分类不工作？

1. 确认 Ollama 已安装并运行: `ollama list`
2. 确认模型已拉取: `ollama pull llama3.1`
3. 如果网络不可用，设置 `use_llm: false` 使用规则分类

### Q: 前端页面空白？

1. 确认后端已启动: `curl http://127.0.0.1:8765/api/v1/system/health`
2. 刷新浏览器
3. 检查浏览器控制台是否有错误

### Q: 如何备份数据？

整个 `data/` 目录包含所有数据：

```bash
# 备份
cp -r data/ data_backup_$(date +%Y%m%d)/

# 恢复
cp -r data_backup_20250621/ data/
```

如果想从头开始，删除 `data/` 目录后重新运行 `uv run python scripts/setup.py`。

### Q: 如何修改分类体系？

编辑 `taxonomy.yaml`，保存后无需重启。新增的分类在下次分类时生效。

### Q: ChromaDB 报错？

ChromaDB 的向量数据在 `data/vectordb/` 中。如果损坏：
```bash
rm -rf data/vectordb/
```
然后在设置页点击"重建全部索引"。

---

## 目录结构

```
deepClassify/
├── README.md                    # [本文件]
├── ARCHITECTURE.md              # 架构设计文档
├── IMPLEMENTATION_PLAN.md       # 实施计划
│
├── config.yaml                  # 配置文件
├── taxonomy.yaml                # 分类体系（可编辑）
│
├── src/                         # 后端源码
├── web_ui/                      # 前端源码
├── scripts/                     # 工具脚本
├── tests/                       # 测试
│
├── data/                        # 运行时数据
│   ├── inbox/                   # 拖入工程的位置 →
│   ├── projects/                # 归档存储（按分类组织）
│   ├── docs/                    # 生成的 MD 文档
│   ├── vectordb/                # ChromaDB 向量库
│   ├── logs/                    # 日志
│   └── database.sqlite          # 工程元数据
│
├── pyproject.toml               # Python 项目配置
└── Makefile                     # 常用命令
```

---

## 常用命令

```bash
make install      # uv sync 安装依赖
make setup        # 初始化 data/ 和数据库
make start        # 启动后端
make start-ui     # 启动前端
make dev          # 同时启动前后端
make test         # 运行测试
make lint         # 代码检查
make clean        # 清理缓存
```

---

## 技术栈

| 层 | 技术 |
|------|------|
| 后端 | Python 3.12+ / FastAPI / SQLAlchemy / ChromaDB |
| 前端 | React 18 / TypeScript / Vite / Tailwind CSS |
| AI | Ollama (llama3.1) / sentence-transformers |
| 存储 | SQLite + ChromaDB |
| 包管理 | uv (Python) / npm (前端) |

---

*DeepClassify v0.1.0 — 本地代码工程，智能管理*
