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

    # 数据文件: 模板 + taxonomy.yaml (用绝对路径避免 PyInstaller 解析问题)
    templates_src = str(ROOT / "src" / "documentor" / "templates")
    taxonomy_src = str(ROOT / "taxonomy.yaml")
    data_args = [
        "--add-data", f"{templates_src}{';'}src/documentor/templates",
        "--add-data", f"{taxonomy_src}{';'}.",

    ]

    # 隐藏导入 (PyInstaller 可能漏掉的)
    hidden_imports = [
        "chromadb", "chromadb.db", "chromadb.api", "chromadb.api.types",
        "chromadb.config", "chromadb.errors", "chromadb.types",
        "chromadb.segment", "chromadb.segment.impl",
        "chromadb.segment.impl.vector",
        "chromadb.segment.impl.vector.local_persistent_hnsw",
        "chromadb.segment.impl.metadata",
        "chromadb.segment.impl.metadata.sqlite",
        "chromadb.ingest", "chromadb.ingest.impl",
        "chromadb.auth", "chromadb.auth.token",
        "chromadb.telemetry", "chromadb.telemetry.product",
        "chromadb.utils", "chromadb.utils.embedding_functions",
        "chromadb.execution", "chromadb.execution.executor",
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


def post_build():
    """构建后处理：复制运行时文件到 dist/backend/。"""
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

    print("[OK] 运行时文件就绪")
    print(f"\n输出: {DIST / 'backend.exe'}")


if __name__ == "__main__":
    if "--clean" in sys.argv:
        clean()
    build()
    post_build()
