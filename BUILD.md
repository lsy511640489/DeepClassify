# DeepClassify 打包与分发指南

## 目录

- [产物概览](#产物概览)
- [环境准备](#环境准备)
- [方式一：完整安装包（推荐）](#方式一完整安装包推荐)
- [方式二：便携版](#方式二便携版)
- [方式三：源码分发（开发版）](#方式三源码分发给开发者)
- [打包原理](#打包原理)
- [常见问题](#常见问题)

---

## 产物概览

DeepClassify 由三部分组成：

| 组件 | 技术栈 | 打包方式 |
|---|---|---|
| 后端服务 | Python / FastAPI / ChromaDB / sentence-transformers | PyInstaller → `backend.exe` |
| 桌面客户端 | .NET / Avalonia | `dotnet publish` → `DeepClassify.App.exe` |
| Web 前端 | React / TypeScript / Vite | 构建后由 FastAPI 静态托管 |

三种分发方式对应三个不同场景：

| 方式 | 产物 | 用户需要 | 适用场景 |
|---|---|---|---|
| 完整安装包 | `DeepClassify-Setup-0.1.0.exe` | 无 | 普通用户一键安装 |
| 便携版 | `dist/publish/` 整个目录 | 无 | 免安装、U盘携带 |
| 源码分发 | 源码 + `uv` | Python 3.12+ / uv | 开发者 / 二次开发 |

---

## 环境准备

### 开发者构建环境

```bash
# 1. Python 3.12+ + uv 包管理器
pip install uv

# 2. .NET 9.0 SDK（桌面端）
# 下载: https://dotnet.microsoft.com/download

# 3. 安装项目依赖
uv sync

# 4. Inno Setup 6（仅完整安装包需要）
# 下载: https://jrsoftware.org/isinfo.php
# 安装后确保 iscc.exe 在 PATH 中，或使用完整路径
```

### 开发环境验证

```bash
# 后端
uv run python -m src.main
# 启动后访问 http://127.0.0.1:8765/api/v1/system/health

# 前端（开发模式，可选）
cd web_ui && npm run dev

# 桌面端
cd desktop_ui/DeepClassify.App && dotnet run
```

---

## 方式一：完整安装包（推荐）

一键构建 → 输出 `.exe` 安装程序，用户双击安装即可使用。

### 构建步骤

```bash
# 执行全流程构建脚本
cd C:\Users\lsy\Desktop\deepClassify
scripts\build_installer.bat
```

### 构建流程详解

```
[1/3] dotnet publish 桌面端
      ↓  输出到 dist/publish/
      ↓  DeepClassify.App.exe + DLLs + 配置文件

[2/3] PyInstaller 构建后端
      ↓  python scripts/build_backend.py
      ↓  输出 dist/backend.exe (约 260MB, --onefile)
      ↓  输出 dist/backend/config.yaml + data/

[3/3] 整合发布目录
      ↓  复制 backend.exe → dist/publish/
      ↓  复制 config.yaml, taxonomy.yaml
      ↓  创建 data/ 子目录
      ↓  运行 iscc scripts/setup.iss → dist/installer/
```

### 输出产物

```
dist/
├── backend.exe                          # PyInstaller 单文件后端
├── backend/
│   ├── config.yaml                      # 用户可编辑配置
│   └── data/                            # 运行时数据目录
│       ├── inbox/                       # 工程拖入目录
│       ├── projects/                    # 归档工程
│       ├── docs/                        # 生成的文档
│       ├── vectordb/                    # ChromaDB 向量库
│       ├── model_cache/                 # 嵌入模型缓存 (~120MB)
│       └── logs/                        # 运行日志
├── publish/                             # 便携版根目录
│   ├── DeepClassify.App.exe            # 桌面端主程序
│   ├── backend.exe                      # 后端服务
│   ├── config.yaml
│   ├── taxonomy.yaml
│   └── data/
└── installer/
    └── DeepClassify-Setup-0.1.0.exe     # 安装程序
```

### 安装程序行为（Inno Setup）

1. 用户双击 `DeepClassify-Setup-0.1.0.exe`
2. 选择安装路径（默认 `C:\Users\<用户名>\AppData\Local\Programs\DeepClassify`）
3. 自动创建桌面快捷方式（可选）
4. 安装后自动启动应用
5. `config.yaml` 和 `taxonomy.yaml` 仅在**首次安装**时写入，升级不会覆盖

### 用户首次使用

```
1. 双击桌面 "DeepClassify" 图标
2. 点击左上角设置图标 → 配置 DeepSeek API Key
3. 将工程文件夹拖入 inbox 目录（或通过 UI 操作）
4. 等待自动扫描、分类、索引完成
5. 在搜索框输入自然语言描述即可检索
```

---

## 方式二：便携版

免安装，适合 U 盘携带或快速分发。用户直接双击 `DeepClassify.App.exe` 即可。

### 构建

```bash
scripts\build_installer.bat
# 构建完成后，dist/publish/ 就是便携版
```

### 使用

```
1. 将 dist/publish/ 整个目录复制到目标机器任意位置
2. 双击 DeepClassify.App.exe
3. 桌面端自动在同目录查找并启动 backend.exe
4. 首次启动会自动创建 data/ 子目录和数据库
```

### 启动顺序（桌面端自动处理）

```
DeepClassify.App.exe 启动
  ├── 1. 检测同目录 backend.exe         ← 优先
  ├── 2. 检测子目录 backend/backend.exe
  └── 3. 检测开发环境 (pyproject.toml) → uv run
  ↓
  轮询 http://127.0.0.1:8765/api/v1/system/health (最多 30s)
  ↓ 就绪后打开主窗口
  ↓ 退出时自动终止 backend.exe
```

---

## 方式三：源码分发（给开发者）

适合需要二次开发、自定义分类规则、或仅使用命令行模式的场景。

### 构建

```bash
scripts\publish.bat
```

### 输出

```
dist/DeepClassify/
├── src/                    # 后端源码
├── pyproject.toml          # Python 依赖声明
├── uv.lock                 # 锁定的依赖版本
├── config.yaml             # 配置文件
├── DeepClassify.App.exe    # 桌面端
├── 启动.bat                # Windows 启动脚本
└── data/
```

### 使用者需要

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) 包管理器
- 首次运行 `uv sync` 安装依赖（约 3-5 分钟）
- 首次搜索时自动下载嵌入模型（约 120MB，需联网）

---

## 打包原理

### PyInstaller 后端打包（`scripts/build_backend.py`）

```
入口: src/main.py
模式: --onefile --console
输出: dist/backend/backend.exe (约 260MB)

打包内容:
  ├── Python 解释器 + 所有 import 依赖
  │   ├── FastAPI + uvicorn + SQLAlchemy
  │   ├── ChromaDB (含 Rust 原生层 chromadb_rust_bindings.pyd)
  │   ├── sentence-transformers + torch + onnxruntime
  │   ├── Jinja2 模板引擎
  │   └── watchdog, httpx, tiktoken 等
  ├── 数据文件 (--add-data)
  │   ├── src/documentor/templates/   (Jinja2 模板)
  │   ├── taxonomy.yaml
  │   ├── chromadb/migrations/        (SQL 迁移文件)
  │   └── chromadb/log_config.yml
  └── 原生二进制 (--add-binary)
      └── chromadb_rust_bindings.pyd  (ChromaDB Rust API)
```

### 构建脚本职责

| 步骤 | 函数 | 作用 |
|---|---|---|
| `build()` | 运行 PyInstaller | 生成 `backend.exe` |
| `_pre_download_model()` | 下载嵌入模型 | 预缓存 `all-MiniLM-L6-v2` 到 `data/model_cache/` |
| `post_build()` | 复制运行时文件 | config.yaml + 创建 data/ 子目录 |

### 嵌入模型预下载

构建时会将 `all-MiniLM-L6-v2` 模型（约 120MB）预下载到分发包的 `data/model_cache/` 目录。这样用户首次使用时就无需联网下载。

运行时，`embedder.py` 检测到本地缓存后会以 `local_files_only=True` 离线加载，加载超时 30 秒。如果缓存不存在，会尝试在线下载，超时 120 秒。

---

## 常见问题

### Q: 打包后检索不到任何结果？

这是最常见的问题，通常有以下几个原因：

**1. 嵌入模型未就绪（最常见）**

语义搜索依赖 sentence-transformers 模型。如果模型下载失败或超时，语义搜索会静默降级为关键词搜索，中文搜索效果很差。

日志中看到这条警告表示模型加载失败：
```
嵌入模型不可用，语义搜索将被禁用
```

**解决：**
- 构建时确保成功执行了模型预下载（`_pre_download_model`）
- 或手动将模型放入 `data/model_cache/models--sentence-transformers--all-MiniLM-L6-v2/`
- 确保首次运行时有网络连接

**2. ChromaDB 初始化失败**

如果日志中出现 ChromaDB 相关错误，通常是因为 Rust 原生层或 SQL 迁移文件未正确打包。

**解决：**
- 确保 `build_backend.py` 中包含了 `chromadb_rust_bindings` 的 hidden import
- 确保 `chromadb/migrations/` 通过 `--add-data` 打包

**3. 数据库路径错误**

如果 `data/database.sqlite` 不存在或路径不对，SQLite FTS5 搜索无法工作。

**解决：**
- 确保 `backend.exe` 在正确的目录下运行（与 `data/` 同级）
- 检查 `config.yaml` 中的 `storage.database_url` 配置

### Q: backend.exe 启动闪退？

```bash
# 用命令行启动查看错误
cd dist/publish
backend.exe
```

常见原因：
- `config.yaml` 不存在 → 构建时检查 `post_build()` 是否执行
- ChromaDB 缺少依赖 → 检查 `--hidden-import` 列表是否完整
- 端口被占用 → 检查 `api.port` 配置（默认 8765）

### Q: 打包后文件太大（~260MB）？

主要体积来自：
- `torch` (~800MB)
- `onnxruntime` (~100MB)  
- `chromadb_rust_bindings` (~60MB)
- `sentence-transformers` + 模型 (~120MB)

**优化方案：** 使用 `--onedir` 代替 `--onefile`，配合 NSIS/Inno Setup 的压缩（lzma2），可将安装包缩小到 ~150MB。

### Q: 如何在无网络环境下使用？

1. 在有网络的机器上执行完整构建（含模型预下载）
2. 使用便携版方式分发
3. 确保 `data/model_cache/` 包含完整的模型文件
4. 目标机器无需联网即可运行

### Q: 开发模式下正常，打包后 ChromaDB 报错？

检查以下 hidden import 是否缺失：
```
chromadb_rust_bindings
chromadb.api.rust
chromadb.db.impl.sqlite
chromadb.segment.impl.manager.local
chromadb.execution.executor.local
```

以及 `--add-data` 是否包含：
```
chromadb/migrations/
chromadb/log_config.yml
```

---

## 版本升级指南

升级时注意保护用户数据：

```
用户数据（不要覆盖）:
  data/database.sqlite      ← SQLite 数据库（含用户索引）
  data/vectordb/            ← ChromaDB 向量库
  data/projects/            ← 工程元数据
  data/docs/                ← 生成的文档
  data/llm_config.json      ← 用户配置的 API Key
  config.yaml               ← 用户可能修改过

可安全覆盖:
  backend.exe               ← 后端主体
  DeepClassify.App.exe      ← 桌面端
  taxonomy.yaml             ← 新版本分类规则
  web_ui/                   ← 前端静态文件
```
