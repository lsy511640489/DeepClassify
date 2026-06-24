"""LLM 摘要生成 — 让大模型阅读源码，用自然语言描述工程功能。"""

from __future__ import annotations

from ..classifier.rules.base import ClassificationResult
from ..scanner.fingerprint import ProjectFingerprint
from ..llm_client import chat
from ..utils.logging import get_logger

logger = get_logger("llm_summary")

SUMMARY_PROMPT = """你是一位资深软件工程师。请阅读以下代码工程的信息和关键源码，用一段自然语言（中文）概括这个工程是做什么的。

格式要求：
- 2-4 句话，简洁专业
- 第一句：工程类型和主要功能
- 第二句：核心技术/算法/框架
- 第三句（可选）：应用场景或用途

## 工程元信息
- 名称: {name}
- 分类: {category}
- 语言: {languages}
- 框架: {frameworks}
- 文件数: {file_count}

## README 摘要
{readme_summary}

## 关键源码
{source_samples}

请直接输出概括文字（不要 JSON，不要前缀）。"""


async def generate_llm_summary(
    fingerprint: ProjectFingerprint,
    classification: ClassificationResult,
) -> str | None:
    """使用 LLM 生成工程功能摘要。返回摘要文本，或带错误原因的 None。"""
    from ..utils.config import get_config
    cfg = get_config()["classifier"]
    if not cfg.get("use_llm", True):
        logger.info("LLM 已禁用，跳过摘要生成")
        return None

    provider = cfg.get("llm_provider", "ollama")
    if provider == "deepseek":
        import os
        from ..llm_client import _load_persisted_config
        persisted = _load_persisted_config()
        if not (persisted.get("api_key") or os.environ.get("DEEPSEEK_API_KEY")):
            logger.warning("LLM 摘要跳过：未设置 DeepSeek API Key")
            return None

    category = "/".join(p for p in [classification.l1, classification.l2, classification.l3] if p)

    prompt = SUMMARY_PROMPT.format(
        name=fingerprint.name,
        category=category,
        languages=", ".join(f"{l}({c})" for l, c in list(fingerprint.language_distribution.items())[:5]),
        frameworks=", ".join(fingerprint.frameworks[:8]) if fingerprint.frameworks else "无",
        file_count=fingerprint.total_files,
        readme_summary=fingerprint.readme_summary or "无",
        source_samples=_fmt_samples(fingerprint.source_samples),
    )

    text = await chat(
        prompt=prompt,
        system="你是一位资深软件工程师，擅长用简洁的中文精确描述代码工程的功能。",
        temperature=0.3,
        max_tokens=200,
        model=cfg.get("deepseek_summary_model", "deepseek-chat"),
    )

    if text and len(text) > 10:
        logger.info(f"LLM 摘要生成成功 ({len(text)} 字)")
        return text

    logger.warning(f"LLM 摘要失败（返回{'空' if not text else f'过短({len(text)}字)'}），使用规则兜底")
    return None


def _fmt_samples(samples: list[dict]) -> str:
    if not samples:
        return "（无）"
    parts = []
    for s in samples[:2]:  # 只取前2个文件
        content = s.get("content", "")[:400]  # 每个最多400字
        parts.append(f"### {s.get('path', 'unknown')}\n```\n{content}\n```")
    return "\n\n".join(parts)
