"""配置加载模块 — 从 config.yaml 读取并验证全部配置。"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv as _load_dotenv


def _get_project_root() -> Path:
    """获取项目根目录（兼容 PyInstaller 打包）。"""
    if getattr(sys, "frozen", False):
        # PyInstaller: exe 所在目录
        return Path(sys.executable).resolve().parent
    # 开发模式: 向上 3 级（src/utils/config.py → 项目根）
    return Path(__file__).resolve().parent.parent.parent


# 默认配置文件路径
DEFAULT_CONFIG_PATH = _get_project_root() / "config.yaml"

# 项目根目录（供其他模块使用）
PROJECT_ROOT = _get_project_root()

# 配置单例
_config: dict[str, Any] | None = None


def load_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """加载 YAML 配置文件，返回配置字典（单例缓存）。"""
    global _config
    if _config is not None:
        return _config

    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH

    # 1. 加载 .env 文件（项目根目录），指定 UTF-8 编码
    env_file = path.parent / ".env"
    if env_file.exists():
        _load_dotenv(env_file, encoding="utf-8")

    if not path.exists():
        raise FileNotFoundError(f"配置文件不存在: {path}")

    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)

    # 解析相对路径为绝对路径（以项目根目录为基准）
    project_root = path.parent
    _resolve_paths(raw, project_root)

    # 应用环境变量覆盖（DEEPC_ 前缀）
    _apply_env_overrides(raw)

    _config = raw
    return raw


def get_config() -> dict[str, Any]:
    """获取已加载的配置（需先调用 load_config）。"""
    if _config is None:
        return load_config()
    return _config


def reload_config(config_path: str | Path | None = None) -> dict[str, Any]:
    """强制重新加载配置。"""
    global _config
    _config = None
    return load_config(config_path)


def _resolve_paths(config: dict, project_root: Path) -> None:
    """将配置中的相对路径转为绝对路径。"""
    path_keys = {
        "watch.inbox_path",
        "documentor.template_dir",
        "storage.projects_root",
        "storage.docs_root",
        "storage.vectordb_path",
    }
    for key in path_keys:
        val = _get_nested(config, key)
        if val and not os.path.isabs(val):
            _set_nested(config, key, str(project_root / val))

    # 特殊处理：sqlite database_url（URL 格式，不是纯文件路径）
    db_url = _get_nested(config, "storage.database_url")
    if db_url and isinstance(db_url, str):
        _set_nested(config, "storage.database_url", _resolve_db_url(db_url, project_root))


def _resolve_db_url(url: str, project_root: Path) -> str:
    """将 SQLite 相对路径 URL 解析为绝对路径 URL。

    "sqlite+aiosqlite:///data/db.sqlite"
    → "sqlite+aiosqlite:////absolute/path/to/data/db.sqlite"
    """
    import re as _re

    # 匹配 sqlite URL 格式: scheme:///path 或 scheme:////path
    m = _re.match(r'^(sqlite(?:\+[^:]+)?:///)(.+)$', url)
    if not m:
        return url  # 不是 sqlite URL，保持原样

    prefix, path_part = m.group(1), m.group(2)

    # Windows 绝对路径 (C:\...) 或 Unix 绝对路径 (/...)
    if _re.match(r'^[A-Za-z]:[\\/]', path_part) or path_part.startswith("/"):
        return url  # 已是绝对路径

    # 相对路径 → 绝对路径
    abs_path = str((project_root / path_part).resolve())
    # Windows 路径转为 URL 友好格式
    abs_path = abs_path.replace("\\", "/")
    return prefix + abs_path


def _apply_env_overrides(config: dict) -> None:
    """应用环境变量覆盖（DEEPC_ 前缀）。"""
    env_mapping = {
        "DEEPC_LLM_PROVIDER": "classifier.llm_provider",
        "DEEPC_OLLAMA_MODEL": "classifier.ollama_model",
        "DEEPC_DEEPSEEK_MODEL": "classifier.deepseek_model",
        "DEEPC_API_HOST": "api.host",
        "DEEPC_API_PORT": "api.port",
        "DEEPC_DATABASE_URL": "storage.database_url",
    }
    for env_key, config_path in env_mapping.items():
        if env_key in os.environ:
            _set_nested(config, config_path, os.environ[env_key])

    # 端口号需要转为 int
    if "DEEPC_API_PORT" in os.environ:
        _set_nested(config, "api.port", int(os.environ["DEEPC_API_PORT"]))


def _get_nested(d: dict, key: str) -> Any:
    """获取嵌套字典值，key 用 '.' 分隔。"""
    keys = key.split(".")
    for k in keys:
        if isinstance(d, dict):
            d = d.get(k)
        else:
            return None
    return d


def _set_nested(d: dict, key: str, value: Any) -> None:
    """设置嵌套字典值，key 用 '.' 分隔。"""
    keys = key.split(".")
    for k in keys[:-1]:
        d = d.setdefault(k, {})
    d[keys[-1]] = value
