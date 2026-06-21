"""处理管道 — 串联 Scanner → Classifier → Documentor 全流程。"""

from __future__ import annotations

import shutil
from pathlib import Path

from .classifier.orchestrator import classify_project
from .classifier.rules.base import ClassificationResult
from .documentor.generator import generate_document
from .scanner.fingerprint import ProjectFingerprint, generate_fingerprint
from .storage.database import get_session_factory
from .storage.repository import (
    create_project,
    save_classification,
    save_document,
    save_metadata,
    update_project_status,
)
from .utils.config import get_config
from .utils.event_bus import get_event_bus
from .utils.logging import get_logger

logger = get_logger("pipeline")


async def process_project(name: str, original_path: str) -> None:
    """完整处理一个新检测到的工程。

    流程: 创建记录 → 扫描 → 分类 → 生成文档 → 归档 → 通知完成
    """
    factory = get_session_factory()
    event_bus = get_event_bus()
    config = get_config()
    project_path = Path(original_path)

    async with factory() as session:
        # ---- 1. 创建工程记录 ----
        project = await create_project(
            session, name=name, original_path=original_path, stored_path=""
        )
        project_id = project.id
        logger.info(f"[{name}] 工程已创建: {project_id}")

        try:
            # ---- 2. 扫描 ----
            await event_bus.emit("project.scan_start", {"project_id": project_id})
            await update_project_status(session, project_id, "scanning")

            fingerprint = await generate_fingerprint(project_path)
            await event_bus.emit("project.scan_done", {"project_id": project_id})
            logger.info(f"[{name}] 扫描完成: {fingerprint.total_files} 文件, "
                        f"{', '.join(fingerprint.frameworks[:5]) or '无框架'}")

            # 保存元数据
            await save_metadata(
                session,
                project_id=project_id,
                languages=list(fingerprint.language_distribution.keys()),
                frameworks=fingerprint.frameworks,
                build_systems=fingerprint.build_systems,
                file_count=fingerprint.total_files,
                total_size_bytes=fingerprint.total_size_bytes,
                code_lines=fingerprint.total_code_lines,
                tree_depth=fingerprint.tree_depth,
                dependencies=fingerprint.dependencies,
                key_files=fingerprint.key_files,
                key_directories=fingerprint.key_directories,
                readme_summary=fingerprint.readme_summary,
            )

            # ---- 3. 分类 ----
            await event_bus.emit("project.classify_start", {"project_id": project_id})
            await update_project_status(session, project_id, "classifying")

            classification = await classify_project(fingerprint)
            await event_bus.emit("project.classify_done", {"project_id": project_id})
            logger.info(f"[{name}] 分类完成: {classification.l1}/{classification.l2}/{classification.l3} "
                        f"(置信度: {classification.confidence:.2f})")

            # 保存分类结果
            path_parts = [p for p in [classification.l1, classification.l2, classification.l3] if p]
            await save_classification(
                session,
                project_id=project_id,
                taxonomy_path=path_parts,
                confidence=classification.confidence,
                method=classification.method,
                reasoning=classification.reasoning,
            )

            # ---- 4. 生成文档 ----
            await event_bus.emit("project.doc_start", {"project_id": project_id})
            await update_project_status(session, project_id, "documenting")

            doc_content = await generate_document(
                fingerprint, classification, project_path=str(project_path)
            )
            await save_document(
                session,
                project_id=project_id,
                content=doc_content,
                summary=fingerprint.readme_summary or f"{classification.l1}/{classification.l2} 工程",
            )
            await event_bus.emit("project.doc_done", {"project_id": project_id})
            logger.info(f"[{name}] 文档生成完成 ({len(doc_content)} 字符)")

            # ---- 5. 建立索引 ----
            await event_bus.emit("project.index_start", {"project_id": project_id})
            await update_project_status(session, project_id, "indexing")

            from .rag_engine.indexer import index_project
            try:
                chunk_count = await index_project(project_id)
                logger.info(f"[{name}] 索引完成 ({chunk_count} chunks)")
            except Exception as e:
                logger.warning(f"[{name}] 索引失败（将继续归档）: {e}")

            # ---- 6. 归档 ----
            await event_bus.emit("project.index_start", {"project_id": project_id})
            await update_project_status(session, project_id, "indexing")

            # 将工程移动到归档目录
            projects_root = Path(config["storage"]["projects_root"])
            archived_path = projects_root / classification.l1
            if classification.l2:
                archived_path = archived_path / classification.l2
                if classification.l3:
                    archived_path = archived_path / classification.l3

            archived_path.mkdir(parents=True, exist_ok=True)
            target = archived_path / project_path.name

            # 避免同名冲突
            if target.exists():
                import uuid
                target = archived_path / f"{project_path.name}_{str(uuid.uuid4())[:8]}"

            shutil.copytree(project_path, target, dirs_exist_ok=True)
            # Windows: .git 内文件为只读，需要先改权限再删除
            def _on_rm_error(func, path, exc_info):
                import os as _os, stat
                _os.chmod(path, stat.S_IWRITE)
                func(path)
            shutil.rmtree(project_path, onerror=_on_rm_error)

            # 更新存储路径
            project.stored_path = str(target.resolve())
            await session.commit()

            # ---- 6. 完成 ----
            await update_project_status(session, project_id, "ready")
            await event_bus.emit("project.ready", {
                "project_id": project_id,
                "name": name,
                "classification": {
                    "l1": classification.l1,
                    "l2": classification.l2,
                    "l3": classification.l3,
                },
                "confidence": classification.confidence,
            })
            logger.info(f"[{name}] ✅ 处理完成!")

        except Exception as e:
            logger.exception(f"[{name}] 处理失败")
            await update_project_status(session, project_id, "error", error_message=str(e))
            await event_bus.emit("project.error", {
                "project_id": project_id,
                "error": str(e),
            })


async def register_pipeline_handlers() -> None:
    """注册管道事件处理器（在应用启动时调用）。"""
    bus = get_event_bus()

    async def on_project_detected(_event_type: str, data: dict) -> None:
        name = data.get("name", "unknown")
        original_path = data.get("original_path", "")
        await process_project(name, original_path)

    async def on_project_reclassify(_event_type: str, data: dict) -> None:
        project_id = data.get("project_id")
        from .storage.repository import get_project
        factory = get_session_factory()
        async with factory() as session:
            p = await get_project(session, project_id)
            if p and p.original_path:
                # 对于重新分类，使用已归档的路径
                await process_project(p.name, p.stored_path or p.original_path)

    await bus.subscribe("project.detected", on_project_detected)
    await bus.subscribe("project.reclassify", on_project_reclassify)
    logger.info("管道事件处理器已注册")
