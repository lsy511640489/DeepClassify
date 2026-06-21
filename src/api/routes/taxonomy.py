"""分类体系路由。"""

from __future__ import annotations

from pathlib import Path

import yaml
from fastapi import APIRouter

router = APIRouter(prefix="/taxonomy", tags=["taxonomy"])

# 分类树文件路径
TAXONOMY_PATH = Path(__file__).resolve().parent.parent.parent.parent / "taxonomy.yaml"


@router.get("")
async def get_taxonomy():
    """获取完整分类树。"""
    if TAXONOMY_PATH.exists():
        with open(TAXONOMY_PATH, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {"taxonomy": {}}
