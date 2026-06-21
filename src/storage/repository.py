"""Repository 层 — 对数据库模型的 CRUD 操作封装。"""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import (
    Classification,
    Document,
    Project,
    ProjectMetadata,
    SearchChunk,
    Tag,
)


# ═══════════════════════════════════════════════
# Project
# ═══════════════════════════════════════════════

async def create_project(
    session: AsyncSession,
    name: str,
    stored_path: str,
    original_path: str | None = None,
) -> Project:
    p = Project(name=name, original_path=original_path, stored_path=stored_path)
    session.add(p)
    await session.commit()
    await session.refresh(p)
    return p


async def get_project(session: AsyncSession, project_id: str) -> Project | None:
    return await session.get(Project, project_id)


async def get_project_with_relations(session: AsyncSession, project_id: str) -> Project | None:
    """获取工程及其所有关联数据。"""
    result = await session.execute(
        select(Project)
        .options(
            selectinload(Project.metadata_),
            selectinload(Project.classifications),
            selectinload(Project.document),
            selectinload(Project.tags),
        )
        .where(Project.id == project_id)
    )
    return result.scalar_one_or_none()


async def list_projects(
    session: AsyncSession,
    status: str | None = None,
    category_l1: str | None = None,
    offset: int = 0,
    limit: int = 50,
    order_by: str = "created_at",
) -> list[Project]:
    """分页列出工程，支持按状态和分类筛选。"""
    stmt = select(Project)

    if status:
        stmt = stmt.where(Project.status == status)

    if category_l1:
        # 子查询：找到当前分类匹配的 project_id
        subq = (
            select(Classification.project_id)
            .where(Classification.category_l1 == category_l1, Classification.is_current == True)
            .subquery()
        )
        stmt = stmt.where(Project.id.in_(subq))

    # 排序
    col = getattr(Project, order_by, Project.created_at)
    stmt = stmt.order_by(col.desc()).offset(offset).limit(limit)

    result = await session.execute(stmt)
    return list(result.scalars().all())


async def update_project_status(
    session: AsyncSession, project_id: str, status: str, error_message: str | None = None
) -> None:
    await session.execute(
        update(Project).where(Project.id == project_id).values(status=status, error_message=error_message)
    )
    await session.commit()


async def delete_project(session: AsyncSession, project_id: str) -> bool:
    p = await session.get(Project, project_id)
    if not p:
        return False
    await session.delete(p)
    await session.commit()
    return True


async def count_projects(session: AsyncSession, status: str | None = None) -> int:
    stmt = select(Project)
    if status:
        stmt = stmt.where(Project.status == status)
    result = await session.execute(stmt)
    return len(result.scalars().all())


# ═══════════════════════════════════════════════
# ProjectMetadata
# ═══════════════════════════════════════════════

async def save_metadata(
    session: AsyncSession,
    project_id: str,
    languages: list[str] | None = None,
    frameworks: list[str] | None = None,
    build_systems: list[str] | None = None,
    file_count: int | None = None,
    total_size_bytes: int | None = None,
    code_lines: int | None = None,
    tree_depth: int | None = None,
    dependencies: list[str] | None = None,
    key_files: list[dict] | None = None,
    key_directories: list[str] | None = None,
    readme_summary: str | None = None,
) -> ProjectMetadata:
    m = ProjectMetadata(
        project_id=project_id,
        languages=json.dumps(languages, ensure_ascii=False) if languages else None,
        frameworks=json.dumps(frameworks, ensure_ascii=False) if frameworks else None,
        build_systems=json.dumps(build_systems, ensure_ascii=False) if build_systems else None,
        file_count=file_count,
        total_size_bytes=total_size_bytes,
        code_lines=code_lines,
        tree_depth=tree_depth,
        dependencies=json.dumps(dependencies, ensure_ascii=False) if dependencies else None,
        key_files=json.dumps(key_files, ensure_ascii=False) if key_files else None,
        key_directories=json.dumps(key_directories, ensure_ascii=False) if key_directories else None,
        readme_summary=readme_summary,
    )
    session.add(m)
    await session.commit()
    return m


async def get_metadata(session: AsyncSession, project_id: str) -> ProjectMetadata | None:
    result = await session.execute(
        select(ProjectMetadata).where(ProjectMetadata.project_id == project_id)
    )
    return result.scalar_one_or_none()


# ═══════════════════════════════════════════════
# Classification
# ═══════════════════════════════════════════════

async def save_classification(
    session: AsyncSession,
    project_id: str,
    taxonomy_path: list[str],
    confidence: float = 0.0,
    method: str = "rule",
    reasoning: str | None = None,
) -> Classification:
    # 将旧的当前分类标记为非当前
    await session.execute(
        update(Classification)
        .where(Classification.project_id == project_id, Classification.is_current == True)
        .values(is_current=False)
    )

    # 解析分类路径
    parts = taxonomy_path + [None, None]  # 补足 3 级
    c = Classification(
        project_id=project_id,
        category_l1=parts[0] or "other",
        category_l2=parts[1] if len(parts) > 1 else None,
        category_l3=parts[2] if len(parts) > 2 else None,
        taxonomy_path=json.dumps(taxonomy_path, ensure_ascii=False),
        confidence=confidence,
        method=method,
        reasoning=reasoning,
        is_current=True,
    )
    session.add(c)
    await session.commit()
    return c


async def get_current_classification(session: AsyncSession, project_id: str) -> Classification | None:
    result = await session.execute(
        select(Classification).where(
            Classification.project_id == project_id, Classification.is_current == True
        )
    )
    return result.scalar_one_or_none()


async def get_classification_history(
    session: AsyncSession, project_id: str
) -> list[Classification]:
    result = await session.execute(
        select(Classification)
        .where(Classification.project_id == project_id)
        .order_by(Classification.classified_at.desc())
    )
    return list(result.scalars().all())


# ═══════════════════════════════════════════════
# Document
# ═══════════════════════════════════════════════

async def save_document(
    session: AsyncSession, project_id: str, content: str, summary: str | None = None
) -> Document:
    # 检查是否已有文档
    existing = await session.execute(
        select(Document).where(Document.project_id == project_id)
    )
    doc = existing.scalar_one_or_none()

    if doc:
        doc.content = content
        doc.summary = summary
        doc.version = doc.version + 1
    else:
        doc = Document(project_id=project_id, content=content, summary=summary)
        session.add(doc)

    await session.commit()
    await session.refresh(doc)
    return doc


async def get_document(session: AsyncSession, project_id: str) -> Document | None:
    result = await session.execute(
        select(Document).where(Document.project_id == project_id)
    )
    return result.scalar_one_or_none()


# ═══════════════════════════════════════════════
# SearchChunk
# ═══════════════════════════════════════════════

async def save_search_chunks(
    session: AsyncSession, chunks: list[dict[str, Any]]
) -> list[SearchChunk]:
    """批量保存搜索分块记录。chunks: [{project_id, chroma_id, chunk_text, section_title, token_count}]"""
    records = [SearchChunk(**c) for c in chunks]
    session.add_all(records)
    await session.commit()
    return records


async def delete_search_chunks(session: AsyncSession, project_id: str) -> None:
    chunks = await session.execute(
        select(SearchChunk).where(SearchChunk.project_id == project_id)
    )
    for c in chunks.scalars():
        await session.delete(c)
    await session.commit()


async def get_search_chunks(session: AsyncSession, project_id: str) -> list[SearchChunk]:
    result = await session.execute(
        select(SearchChunk).where(SearchChunk.project_id == project_id)
    )
    return list(result.scalars().all())


# ═══════════════════════════════════════════════
# Stats
# ═══════════════════════════════════════════════

async def get_stats(session: AsyncSession) -> dict[str, Any]:
    """获取仪表盘统计信息。"""
    total = await count_projects(session)
    ready = await count_projects(session, status="ready")

    # 按一级分类统计
    result = await session.execute(
        select(Classification.category_l1, Classification.project_id).where(
            Classification.is_current == True
        )
    )
    cat_counts: dict[str, set] = {}
    for cat, pid in result:
        cat_counts.setdefault(cat, set()).add(pid)

    return {
        "total_projects": total,
        "ready_projects": ready,
        "processing_projects": total - ready,
        "categories": {k: len(v) for k, v in cat_counts.items()},
    }
