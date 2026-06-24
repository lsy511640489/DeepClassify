"""分类体系 — 加载 + 查询 taxonomy.yaml。"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml


def _get_project_root() -> Path:
    """获取项目根目录（兼容 PyInstaller 打包）。"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent.parent


TAXONOMY_PATH = _get_project_root() / "taxonomy.yaml"

_taxonomy: dict[str, Any] | None = None


def load_taxonomy() -> dict[str, Any]:
    """加载分类树定义。"""
    global _taxonomy
    if _taxonomy is not None:
        return _taxonomy
    with open(TAXONOMY_PATH, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    _taxonomy = raw.get("taxonomy", {})
    return _taxonomy


def get_top_level_categories() -> list[str]:
    """获取所有一级分类 key 列表。"""
    return list(load_taxonomy().keys())


def get_category_label(cat_key: str) -> str:
    """获取分类的中文标签。"""
    tax = load_taxonomy()
    for l1_key, l1_node in tax.items():
        if l1_key == cat_key:
            return l1_node.get("label", cat_key)
        children = l1_node.get("children", {})
        for l2_key, l2_node in children.items():
            if l2_key == cat_key:
                return l2_node.get("label", l2_key) if isinstance(l2_node, dict) else l2_key
    return cat_key


def get_category_children(cat_key: str) -> list[str]:
    """获取分类的子类列表。"""
    tax = load_taxonomy()
    for l1_key, l1_node in tax.items():
        if l1_key == cat_key:
            children = l1_node.get("children", {})
            return list(children.keys())
    return []


def validate_path(path: list[str]) -> bool:
    """验证分类路径在分类树中是否合法（允许 LLM 创建任意新类别）。"""
    if not path:
        return False
    tax = load_taxonomy()

    # LLM 可以自由创建新的一级/二级/三级分类
    if path[0] not in tax:
        return True  # AI 自创的新一级分类，允许

    if len(path) >= 2:
        l1 = tax[path[0]]
        children = l1.get("children", {})
        if path[1] not in children:
            return True  # LLM 可以创建新的二级分类

        if len(path) >= 3:
            l2 = children[path[1]]
            if isinstance(l2, dict):
                l2_children = l2.get("children", [])
                if isinstance(l2_children, list):
                    if path[2] not in l2_children:
                        return True  # LLM 可以创建新的三级分类

    return True


def format_taxonomy_for_llm() -> str:
    """生成供 LLM prompt 使用的分类体系描述。"""
    tax = load_taxonomy()
    lines = ["## 现有分类体系\n"]
    for l1_key, l1_node in tax.items():
        label = l1_node.get("label", l1_key)
        icon = l1_node.get("icon", "")
        lines.append(f"- **{l1_key}** ({icon} {label})")
        children = l1_node.get("children", {})
        for l2_key, l2_node in children.items():
            if isinstance(l2_node, dict):
                l2_label = l2_node.get("label", l2_key)
                l2_children = l2_node.get("children", [])
                lines.append(f"  - `{l2_key}`: {l2_label}")
                if l2_children:
                    for l3 in l2_children:
                        lines.append(f"    - `{l3}`")
            else:
                lines.append(f"  - `{l2_key}`")
    lines.append("\n你可以自由创建新的 l1 / l2 / l3 分类。如果工程不符合任何已有类别，请创建最能描述它的新类别。")
    return "\n".join(lines)
