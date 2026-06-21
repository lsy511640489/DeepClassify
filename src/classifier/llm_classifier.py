"""AI 分类器 ★ — LLM 读取源码样本，自主判断工程类型。"""

from __future__ import annotations

import json as _json
import re

from ..scanner.fingerprint import ProjectFingerprint
from ..utils.config import get_config
from ..utils.logging import get_logger
from .taxonomy import format_taxonomy_for_llm, get_top_level_categories

logger = get_logger("llm_classifier")


# 分类输出 JSON schema（通过 prompt 约束）
CLASSIFY_PROMPT_TEMPLATE = """你是代码工程分类专家。分析以下工程信息，判断它属于什么类型。

## 规则
1. **l1**（一级分类）必须最能描述这个工程的本质。候选: {l1_candidates}
2. **l2**（二级分类）是具体框架/平台，如 stm32, arduino, langchain, react 等。可以创建新的。
3. **l3**（三级分类）是应用领域，如 motor-control, iot-sensor 等。可以创建新的。
4. **confidence** 是 0-1 的置信度
5. **reasoning** 用 1-2 句中文解释你的判断依据
6. 不要被现有分类树限制 — 如果工程不符合任何已有分类，创建最准确的新类别

{taxonomy_tree}

## 工程指纹
- **工程名**: {name}
- **语言分布**: {languages}
- **检测到的框架**: {frameworks}
- **构建系统**: {build_systems}
- **依赖**: {dependencies}
- **关键文件**: {key_files}
- **关键目录**: {key_dirs}
- **README 摘要**: {readme_summary}

## 预筛线索（仅供参考，你应独立判断）
{hard_clues}

## 关键源码样本
{source_samples}

请严格按以下 JSON 格式输出（不要输出其他内容）：
```json
{{
    "l1": "一级分类key",
    "l2": "二级分类key",
    "l3": "三级分类key",
    "confidence": 0.85,
    "reasoning": "判断依据"
}}
```"""


async def classify_with_llm(
    fingerprint: ProjectFingerprint,
    clues: dict,
) -> dict | None:
    """使用 LLM 对工程进行分类。返回 {l1, l2, l3, confidence, reasoning} 或 None。"""
    config = get_config()
    classifier_cfg = config["classifier"]

    if not classifier_cfg.get("use_llm", True):
        logger.info("LLM 分类已禁用，跳过")
        return None

    provider = classifier_cfg.get("llm_provider", "ollama")

    if provider == "ollama":
        return await _classify_with_ollama(fingerprint, clues, classifier_cfg)
    elif provider == "claude":
        return await _classify_with_claude(fingerprint, clues, classifier_cfg)
    else:
        logger.warning(f"未知 LLM provider: {provider}")
        return None


async def _classify_with_ollama(
    fingerprint: ProjectFingerprint,
    clues: dict,
    cfg: dict,
) -> dict | None:
    """通过 Ollama 本地模型分类。"""
    import httpx

    model = cfg.get("ollama_model", "llama3.1")
    base_url = cfg.get("ollama_base_url", "http://localhost:11434")

    # 准备源码样本
    source_samples = _format_source_samples(fingerprint.source_samples)

    prompt = CLASSIFY_PROMPT_TEMPLATE.format(
        l1_candidates=", ".join(get_top_level_categories()),
        taxonomy_tree=format_taxonomy_for_llm(),
        name=fingerprint.name,
        languages=_format_languages(fingerprint.language_distribution),
        frameworks=", ".join(fingerprint.frameworks) if fingerprint.frameworks else "无",
        build_systems=", ".join(fingerprint.build_systems) if fingerprint.build_systems else "无",
        dependencies=", ".join(fingerprint.dependencies[:30]) if fingerprint.dependencies else "无",
        key_files=", ".join(kf["path"] for kf in fingerprint.key_files[:10]),
        key_dirs=", ".join(fingerprint.key_directories[:10]),
        readme_summary=fingerprint.readme_summary or "无",
        hard_clues=_format_clues(clues) if clues.get("hard_signals") else "无预筛线索",
        source_samples=source_samples,
    )

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{base_url}/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.1, "num_predict": 256},
                },
            )
            resp.raise_for_status()
            data = resp.json()
            response_text = data.get("response", "")

        result = _parse_json_response(response_text)
        if result:
            logger.info(f"LLM 分类结果: {result['l1']}/{result.get('l2','')}/{result.get('l3','')} "
                        f"(置信度: {result.get('confidence',0)})")
        return result
    except httpx.ConnectError:
        logger.warning("无法连接 Ollama 服务，请确保 Ollama 已启动")
        return None
    except Exception as e:
        logger.error(f"Ollama 分类失败: {e}")
        return None


async def _classify_with_claude(
    fingerprint: ProjectFingerprint,
    clues: dict,
    cfg: dict,
) -> dict | None:
    """通过 Claude API 分类（占位，后续集成 Anthropic SDK）。"""
    logger.warning("Claude API 集成尚未实现，请使用 Ollama")
    return None


def _format_languages(dist: dict[str, int]) -> str:
    if not dist:
        return "未知"
    items = sorted(dist.items(), key=lambda x: x[1], reverse=True)
    return ", ".join(f"{lang}({count}文件)" for lang, count in items[:5])


def _format_clues(clues: dict) -> str:
    signals = clues.get("hard_signals", [])
    if not signals:
        return "无"
    lines = []
    for s in signals:
        if isinstance(s, tuple):
            lines.append(f"- {s[0]} → 可能属于 {s[1]}（{s[2]}）")
        else:
            lines.append(f"- {s}")
    return "\n".join(lines)


def _format_source_samples(samples: list[dict]) -> str:
    if not samples:
        return "（无源码样本）"
    parts = []
    for s in samples[:5]:
        path = s.get("path", "unknown")
        content = s.get("content", "")
        # 截断过长内容
        if len(content) > 1500:
            content = content[:1500] + "\n... (截断)"
        parts.append(f"### {path}\n```\n{content}\n```")
    return "\n\n".join(parts)


def _parse_json_response(text: str) -> dict | None:
    """从 LLM 响应中提取 JSON 分类结果。"""
    # 尝试提取 JSON 块
    json_match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL)
    if json_match:
        text = json_match.group(1)

    # 清理并解析
    text = text.strip()
    # 尝试找到第一个 { 到最后一个 }
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        text = text[start:end + 1]

    try:
        data = _json.loads(text)
    except _json.JSONDecodeError:
        # 尝试修复常见问题
        text = re.sub(r',\s*}', '}', text)
        text = re.sub(r',\s*]', ']', text)
        try:
            data = _json.loads(text)
        except _json.JSONDecodeError:
            logger.warning(f"无法解析 LLM 响应 JSON: {text[:200]}")
            return None

    required = {"l1", "confidence"}
    if not required.issubset(data.keys()):
        logger.warning(f"LLM 响应缺少必要字段: {data.keys()}")
        return None

    return {
        "l1": data["l1"],
        "l2": data.get("l2"),
        "l3": data.get("l3"),
        "confidence": float(data.get("confidence", 0.0)),
        "reasoning": data.get("reasoning", ""),
    }
