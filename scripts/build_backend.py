"""
构建后端 standalone exe — 使用 PyInstaller 将 Python 后端打包为单个可执行文件。

用法:
    python scripts/build_backend.py          # 构建
    python scripts/build_backend.py --clean  # 清理后构建

输出:
    dist/backend/backend.exe
    dist/backend/config.yaml  (模板，用户可编辑)
    dist/backend/data/        (空目录，运行时创建)
"""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist" / "backend"


def clean():
    """清理旧的构建产物。"""
    for d in [DIST, ROOT / "build", ROOT / "__pycache__"]:
        if d.exists():
            shutil.rmtree(d)
    for spec in ROOT.glob("*.spec"):
        spec.unlink()
    print("[OK] Clean done")


def build():
    """运行 PyInstaller 构建。"""
    DIST.mkdir(parents=True, exist_ok=True)

    # 定位 site-packages 中的 chromadb 依赖文件
    import site as _site
    _site_packages = _site.getsitepackages()[0]
    _chromadb_migrations = str(Path(_site_packages) / "chromadb" / "migrations")
    _chromadb_log_config = str(Path(_site_packages) / "chromadb" / "log_config.yml")
    _rust_pyd = str(Path(_site_packages) / "chromadb_rust_bindings" / "chromadb_rust_bindings.pyd")

    # 数据文件: 模板 + taxonomy.yaml + chromadb 运行时文件 (用绝对路径避免 PyInstaller 解析问题)
    templates_src = str(ROOT / "src" / "documentor" / "templates")
    taxonomy_src = str(ROOT / "taxonomy.yaml")
    data_args = [
        "--add-data", f"{templates_src}{';'}src/documentor/templates",
        "--add-data", f"{taxonomy_src}{';'}.",

    ]

    # ChromaDB SQL 迁移文件 (运行时初始化内部数据库必需)
    if Path(_chromadb_migrations).exists():
        data_args += [
            "--add-data", f"{_chromadb_migrations}{';'}chromadb/migrations",
        ]
    # ChromaDB 日志配置
    if Path(_chromadb_log_config).exists():
        data_args += [
            "--add-data", f"{_chromadb_log_config}{';'}chromadb",
        ]

    # chromadb_rust_bindings .pyd (原生层，PyInstaller 可能不自动收集)
    binary_args = []
    if Path(_rust_pyd).exists():
        binary_args += [
            "--add-binary", f"{_rust_pyd}{';'}chromadb_rust_bindings",
        ]

    # 隐藏导入 (PyInstaller 可能漏掉的)
    hidden_imports = [
        # ChromaDB core + Rust API (v1.5.x default impl)
        "chromadb", "chromadb.db", "chromadb.api", "chromadb.api.types",
        "chromadb.api.rust",        # Default chroma_api_impl (RustBindingsAPI)
        "chromadb.config", "chromadb.errors", "chromadb.types",
        "chromadb.segment", "chromadb.segment.impl",
        "chromadb.segment.impl.vector",
        "chromadb.segment.impl.vector.local_persistent_hnsw",
        "chromadb.segment.impl.metadata",
        "chromadb.segment.impl.metadata.sqlite",
        "chromadb.segment.impl.manager.local",  # Default segment manager
        "chromadb.ingest", "chromadb.ingest.impl",
        "chromadb.ingest.impl.simple_policy",   # Default ingest policy
        "chromadb.db.impl.sqlite",              # Default sysdb / producer / consumer
        "chromadb.auth", "chromadb.auth.token",
        "chromadb.telemetry", "chromadb.telemetry.product",
        "chromadb.utils", "chromadb.utils.embedding_functions",
        "chromadb.execution", "chromadb.execution.executor",
        "chromadb.execution.executor.local",    # Default executor
        "chromadb_rust_bindings",               # Native .pyd (separate package)
        "pypika", "pypika.queries",
        "sentence_transformers", "sentence_transformers.models",
        "torch", "torchvision",
        "uvicorn.logging", "uvicorn.loops", "uvicorn.loops.auto",
        "uvicorn.protocols", "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "fastapi", "fastapi.middleware",
        "sqlalchemy", "sqlalchemy.ext.asyncio",
        "aiosqlite",
        "jinja2", "jinja2.ext",
        "watchdog", "watchdog.observers",
        "httpx", "httpcore",
        "yaml", "dotenv",
        "onnxruntime", "onnxruntime.capi",
        "huggingface_hub",
        "tiktoken", "tiktoken_ext",
    ]

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name", "backend",
        "--onefile",
        "--console",
        "--clean",
        "--distpath", str(DIST.parent),
        "--workpath", str(ROOT / "build" / "pyinstaller"),
        "--specpath", str(ROOT / "build"),
        "--noconfirm",
        *data_args,
        *binary_args,
        *(f"--hidden-import={m}" for m in hidden_imports),
        str(ROOT / "src" / "main.py"),
    ]

    print(f"-> 运行 PyInstaller...")
    print(f"  输出目录: {DIST.parent}")
    result = subprocess.run(cmd, cwd=str(ROOT))
    if result.returncode != 0:
        print("[FAIL] PyInstaller 构建失败!")
        sys.exit(1)

    print("[OK] backend.exe 构建成功")


def _pre_download_model(dist_dir: Path) -> None:
    """预下载 sentence-transformers 嵌入模型到分发包的 model_cache 目录。

    这样打包后的应用无需联网即可加载模型，避免 8 秒超时导致语义搜索不可用。
    """
    import yaml as _yaml

    config_path = dist_dir / "config.yaml"
    if not config_path.exists():
        print("[WARN] config.yaml 不存在，跳过模型预下载")
        return

    with open(config_path, "r", encoding="utf-8") as f:
        config = _yaml.safe_load(f)

    model_name = config.get("rag", {}).get("embedding_model", "all-MiniLM-L6-v2")
    vectordb_path = config.get("storage", {}).get("vectordb_path", "./data/vectordb")
    cache_dir = str(dist_dir / "data" / "model_cache")

    print(f"-> 预下载嵌入模型: {model_name} -> {cache_dir}")
    print("   (首次运行需从 HuggingFace 下载 ~120MB，请耐心等待)")

    try:
        from sentence_transformers import SentenceTransformer

        # 使用较宽容的超时下载模型
        model = SentenceTransformer(
            model_name,
            trust_remote_code=True,
            cache_folder=cache_dir,
        )
        # 触发一次编码以验证模型可用
        dim = model.get_sentence_embedding_dimension()
        print(f"   [OK] 嵌入模型已缓存 (维度: {dim})")
    except Exception as e:
        print(f"   [WARN] 模型预下载失败: {e}")
        print(f"   打包应用首次启动时将尝试在线下载（需网络连接）")


def post_build(with_model: bool = True):
    """构建后处理：复制运行时文件到 dist/backend/，预下载嵌入模型。"""
    print("-> 复制运行时文件...")

    # 复制 config.yaml 模板（用户可编辑）
    config_src = ROOT / "config.yaml"
    config_dst = DIST / "config.yaml"
    if config_src.exists() and not config_dst.exists():
        shutil.copy2(config_src, config_dst)

    # 创建运行时数据目录
    for subdir in ["inbox", "projects", "docs", "vectordb", "logs"]:
        (DIST / "data" / subdir).mkdir(parents=True, exist_ok=True)

    # 创建 .gitkeep 以防 data 目录为空
    for subdir in ["inbox", "projects", "docs"]:
        keep = DIST / "data" / subdir / ".gitkeep"
        keep.touch()

    # 预下载嵌入模型（使打包应用可离线运行语义搜索）
    if with_model:
        _pre_download_model(DIST)

    print("[OK] 运行时文件就绪")
    print(f"\n输出: {DIST / 'backend.exe'}")


if __name__ == "__main__":
    if "--clean" in sys.argv:
        clean()
    build()
    post_build()
