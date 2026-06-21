"""文档分块器 — 按 MD 标题层级切分，保留上下文。"""

from __future__ import annotations

import re

from ..utils.config import get_config

# Markdown 标题正则
HEADING_RE = re.compile(r"^(#{1,4})\s+(.+)$", re.MULTILINE)


def chunk_document(content: str) -> list[dict]:
    """将 Markdown 文档切分为可搜索的文本块。

    Returns:
        [{text, section_title, chunk_index}]
    """
    config = get_config()
    chunk_size = config["rag"]["chunk_size"]
    chunk_overlap = config["rag"]["chunk_overlap"]

    # Step 1: 按标题分节
    sections = _split_by_headings(content)

    # Step 2: 每个节按大小再切分
    chunks: list[dict] = []
    idx = 0
    for section in sections:
        section_chunks = _split_long_text(
            section["text"], chunk_size, chunk_overlap
        )
        for sc in section_chunks:
            chunks.append({
                "text": sc,
                "section_title": section["title"],
                "chunk_index": idx,
            })
            idx += 1

    return chunks


def _split_by_headings(content: str) -> list[dict]:
    """按 ## 和 ### 标题将文档切分为 section。"""
    lines = content.split("\n")
    sections: list[dict] = []
    current_title = "概述"
    current_lines: list[str] = []

    for line in lines:
        m = HEADING_RE.match(line)
        if m and m.group(1) in ("##", "###"):
            # 保存当前 section
            if current_lines:
                text = "\n".join(current_lines).strip()
                if len(text) > 20:
                    sections.append({"title": current_title, "text": text})
            # 开始新 section
            current_title = m.group(2).strip()
            current_lines = []
        else:
            current_lines.append(line)

    # 最后一个 section
    if current_lines:
        text = "\n".join(current_lines).strip()
        if len(text) > 20:
            sections.append({"title": current_title, "text": text})

    return sections


def _split_long_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """将过长的文本按字符数切分为多个块（尽量保持段落完整）。"""
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        if end >= len(text):
            chunks.append(text[start:].strip())
            break

        # 尽量在段落边界切断
        chunk = text[start:end]
        # 找最近的换行符
        last_nl = chunk.rfind("\n", chunk_size // 2)
        if last_nl > 0:
            end = start + last_nl

        chunks.append(text[start:end].strip())
        start = end - overlap if end - overlap > start else end

    return chunks
