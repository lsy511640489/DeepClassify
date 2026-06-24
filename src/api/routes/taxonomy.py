"""分类体系路由。"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml
from fastapi import APIRouter

router = APIRouter(prefix="/taxonomy", tags=["taxonomy"])


def _get_project_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent.parent.parent


# 分类树文件路径
TAXONOMY_PATH = _get_project_root() / "taxonomy.yaml"


@router.get("")
async def get_taxonomy():
    """获取完整分类树。"""
    if TAXONOMY_PATH.exists():
        with open(TAXONOMY_PATH, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {"taxonomy": {}}
