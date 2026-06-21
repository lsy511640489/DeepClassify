"""文档生成器 — 基于指纹 + 分类结果 → Markdown 文档。"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from ..classifier.rules.base import ClassificationResult
from ..scanner.fingerprint import ProjectFingerprint
from ..utils.config import get_config
from ..utils.logging import get_logger

logger = get_logger("documentor")

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"

# l1 → 模板文件映射
TEMPLATE_MAP = {
    "embedded": "embedded.md.j2",
    "ai-ml": "ai_ml.md.j2",
    "web": "web.md.j2",
    "mobile": "default.md.j2",
    "fpga": "default.md.j2",
    "system": "default.md.j2",
    "tool": "default.md.j2",
    "library": "default.md.j2",
    "other": "default.md.j2",
}


async def generate_document(
    fingerprint: ProjectFingerprint,
    classification: ClassificationResult,
    project_path: str = "",
    llm_summary: str | None = None,
) -> str:
    """生成 Markdown 文档内容。

    Args:
        fingerprint: 工程指纹
        classification: 分类结果
        project_path: 工程原始路径
        llm_summary: LLM 生成的功能摘要（优先使用，None 则自动生成）
    """
    env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)))
    template_name = TEMPLATE_MAP.get(classification.l1, "default.md.j2")
    template = env.get_template(template_name)

    # 语言分布格式化
    languages = ", ".join(
        f"{lang} ({count} files)"
        for lang, count in list(fingerprint.language_distribution.items())[:8]
    ) if fingerprint.language_distribution else "未知"

    # 构建指令推断
    build_instructions = _infer_build_instructions(fingerprint, classification)

    # MCU 信息（嵌入式专属）
    mcu_info = _extract_mcu_info(fingerprint) if classification.l1 == "embedded" else None

    # 三个独立摘要来源
    readme_overview = fingerprint.readme_summary or None
    rule_overview = _auto_summary(fingerprint, classification)
    llm_overview = llm_summary  # None 表示 LLM 未启用/失败

    # 诊断 LLM 失败原因
    llm_disabled_reason = None
    if not llm_overview:
        cfg = get_config()["classifier"]
        if not cfg.get("use_llm", True):
            llm_disabled_reason = "LLM 已关闭（config.yaml → use_llm: false）"
        elif cfg.get("llm_provider") == "deepseek" and not __import__("os").environ.get("DEEPSEEK_API_KEY"):
            llm_disabled_reason = "未设置 DEEPSEEK_API_KEY（检查 .env 文件）"
        else:
            llm_disabled_reason = "API 调用失败或超时（检查网络和 DeepSeek 余额）"

    context = {
        "name": fingerprint.name,
        "readme_overview": readme_overview,
        "rule_overview": rule_overview,
        "llm_overview": llm_overview,
        "llm_disabled_reason": llm_disabled_reason,
        "l1_label": _get_label(classification.l1),
        "l2_label": _get_label(classification.l2) if classification.l2 else None,
        "l3_label": _get_label(classification.l3) if classification.l3 else None,
        "confidence": classification.confidence,
        "reasoning": classification.reasoning,
        "method": classification.method,
        "languages": languages,
        "frameworks": ", ".join(fingerprint.frameworks) if fingerprint.frameworks else None,
        "build_systems": ", ".join(fingerprint.build_systems) if fingerprint.build_systems else None,
        "dependencies": fingerprint.dependencies,
        "key_files": fingerprint.key_files,
        "key_directories": fingerprint.key_directories,
        "total_files": fingerprint.total_files,
        "code_lines": fingerprint.total_code_lines,
        "size_mb": round(fingerprint.total_size_bytes / (1024 * 1024), 2),
        "tree_depth": fingerprint.tree_depth,
        "build_instructions": build_instructions,
        "mcu_info": mcu_info,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "project_path": project_path,
    }

    doc = template.render(**context)
    logger.info(f"文档生成完成: {fingerprint.name} ({len(doc)} 字符)")
    return doc


def _infer_build_instructions(fp: ProjectFingerprint, cls: ClassificationResult) -> str | None:
    """从构建系统推断构建指令。"""
    bs = fp.build_systems
    if "CMake" in bs and "Makefile" in bs:
        return "mkdir build && cd build && cmake .. && make"
    if "CMake" in bs:
        return "mkdir build && cd build && cmake .. && make"
    if "Makefile" in bs:
        return "make"
    if "npm" in bs:
        return "npm install && npm run dev"
    if "pip/uv" in bs:
        has_uv = any("uv" in kf.get("path", "") for kf in fp.key_files)
        return "uv sync && uv run python main.py" if has_uv else \
               "pip install -r requirements.txt && python main.py"
    if "PlatformIO" in bs:
        return "pio run"
    if "Cargo" in bs:
        return "cargo build"
    return None


def _extract_mcu_info(fp: ProjectFingerprint) -> dict[str, str] | None:
    """从指纹中提取 MCU 信息（嵌入式工程）。"""
    info: dict[str, str] = {}
    # 尝试从 .ioc 文件获取信息（在 fingerprint 阶段已解析）
    # 从框架中提取
    stm32_fws = [fw for fw in fp.frameworks if "STM32" in fw]
    if stm32_fws:
        info["系列"] = ", ".join(stm32_fws)
    if "FreeRTOS" in fp.frameworks:
        info["RTOS"] = "FreeRTOS"
    if "ESP-IDF" in fp.frameworks:
        info["平台"] = "ESP32"
    return info if info else None


def _auto_summary(fp: ProjectFingerprint, cls: ClassificationResult) -> str:
    """自动生成工程摘要（当无 README 时）。"""
    parts = [f"{fp.name} 是一个"]
    l1_label = _get_label(cls.l1)
    parts.append(l1_label)
    if cls.l2:
        parts.append(f"({_get_label(cls.l2)})")
    parts.append("工程。")

    if fp.language_distribution:
        top = list(fp.language_distribution.items())[:3]
        langs = [f"{l}({c}文件)" for l, c in top]
        parts.append(f" 主要语言: {', '.join(langs)}。")

    if fp.frameworks:
        parts.append(f" 使用框架: {', '.join(fp.frameworks[:5])}。")

    if fp.dependencies:
        parts.append(f" 包含 {len(fp.dependencies)} 个外部依赖。")

    return "".join(parts)


def _get_label(key: str | None) -> str:
    """获取分类 key 的中文标签。"""
    if not key:
        return ""
    from ..classifier.taxonomy import get_category_label
    return get_category_label(key)
