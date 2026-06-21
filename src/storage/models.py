"""SQLAlchemy ORM 模型定义 — 全部数据表结构。"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


# ---- 多对多关联表 ----
project_tag_table = Table(
    "project_tags",
    Base.metadata,
    Column("project_id", String, ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", String, ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)


# ---- 工程主表 ----
class Project(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    original_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    stored_path: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="detected", index=True
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now, onupdate=_now)

    # 关系
    metadata_: Mapped["ProjectMetadata | None"] = relationship(
        "ProjectMetadata", back_populates="project", uselist=False, cascade="all, delete-orphan"
    )
    classifications: Mapped[list["Classification"]] = relationship(
        "Classification", back_populates="project", cascade="all, delete-orphan"
    )
    document: Mapped["Document | None"] = relationship(
        "Document", back_populates="project", uselist=False, cascade="all, delete-orphan"
    )
    search_chunks: Mapped[list["SearchChunk"]] = relationship(
        "SearchChunk", back_populates="project", cascade="all, delete-orphan"
    )
    tags: Mapped[list["Tag"]] = relationship(
        "Tag", secondary=project_tag_table, back_populates="projects"
    )

    def __repr__(self) -> str:
        return f"<Project id={self.id} name={self.name}>"


# ---- 工程元数据 ----
class ProjectMetadata(Base):
    __tablename__ = "project_metadata"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    languages: Mapped[str | None] = mapped_column(Text, nullable=True)        # JSON: ["C", "Python"]
    frameworks: Mapped[str | None] = mapped_column(Text, nullable=True)       # JSON: ["STM32-HAL"]
    build_systems: Mapped[str | None] = mapped_column(Text, nullable=True)    # JSON: ["CMake"]
    file_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    code_lines: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tree_depth: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dependencies: Mapped[str | None] = mapped_column(Text, nullable=True)     # JSON
    key_files: Mapped[str | None] = mapped_column(Text, nullable=True)        # JSON
    key_directories: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON
    readme_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped["Project"] = relationship("Project", back_populates="metadata_")

    def __repr__(self) -> str:
        return f"<ProjectMetadata project_id={self.project_id}>"


# ---- 分类结果 ----
class Classification(Base):
    __tablename__ = "classifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category_l1: Mapped[str] = mapped_column(String(64), nullable=False)
    category_l2: Mapped[str | None] = mapped_column(String(64), nullable=True)
    category_l3: Mapped[str | None] = mapped_column(String(64), nullable=True)
    taxonomy_path: Mapped[str] = mapped_column(Text, nullable=False)  # JSON: ["embedded","stm32","motor"]
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    method: Mapped[str] = mapped_column(String(16), nullable=False, default="rule")  # rule | llm | hybrid
    reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)  # AI 判断依据
    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    classified_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now)

    project: Mapped["Project"] = relationship("Project", back_populates="classifications")

    def __repr__(self) -> str:
        return f"<Classification {self.category_l1}/{self.category_l2}/{self.category_l3}>"


# ---- 文档 ----
class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    project: Mapped["Project"] = relationship("Project", back_populates="document")

    def __repr__(self) -> str:
        return f"<Document project_id={self.project_id}>"


# ---- 搜索分块 ----
class SearchChunk(Base):
    __tablename__ = "search_chunks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chroma_id: Mapped[str] = mapped_column(String(128), nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    section_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    indexed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=_now)

    project: Mapped["Project"] = relationship("Project", back_populates="search_chunks")

    def __repr__(self) -> str:
        return f"<SearchChunk project_id={self.project_id} chroma_id={self.chroma_id}>"


# ---- 标签 ----
class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)

    projects: Mapped[list["Project"]] = relationship(
        "Project", secondary=project_tag_table, back_populates="tags"
    )

    def __repr__(self) -> str:
        return f"<Tag name={self.name}>"
