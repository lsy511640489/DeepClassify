"""分类编排器 — 三阶段分类流程：预筛 → AI分类 → 校验。"""

from __future__ import annotations

from ..scanner.fingerprint import ProjectFingerprint
from ..utils.config import get_config
from ..utils.logging import get_logger
from .llm_classifier import classify_with_llm
from .rule_prefilter import prefilter
from .rule_validator import validate
from .rules.base import ClassificationResult

logger = get_logger("classifier")

# 降级规则（按优先级排序）
FALLBACK_RULES: list = []


def _get_fallback_rules() -> list:
    """懒加载降级规则列表。"""
    global FALLBACK_RULES
    if FALLBACK_RULES:
        return FALLBACK_RULES

    from .rules.embedded import STM32Rule, ArduinoRule, ESP32Rule, FreeRTOSRule, GeneralEmbeddedRule
    from .rules.ai_ml import LangChainRule, PyTorchRule, TensorFlowRule, GeneralAIMLRule
    from .rules.web import ReactRule, VueRule, FastAPIRule, DjangoRule, FlaskRule, ExpressRule, GeneralWebRule
    from .rules.fpga import VivadoRule, VerilogRule, VHDLRule, HLSRule
    from .rules.mobile import FlutterRule, ReactNativeRule, AndroidRule
    from .rules.other import SystemRule, ToolRule, LibraryRule, UnknownRule

    FALLBACK_RULES.extend([
        STM32Rule(), ArduinoRule(), ESP32Rule(), FreeRTOSRule(),
        VivadoRule(), VerilogRule(), VHDLRule(), HLSRule(),
        LangChainRule(), PyTorchRule(), TensorFlowRule(),
        ReactRule(), VueRule(), FastAPIRule(), DjangoRule(), FlaskRule(), ExpressRule(),
        FlutterRule(), ReactNativeRule(), AndroidRule(),
        SystemRule(), ToolRule(), LibraryRule(),
        GeneralEmbeddedRule(), GeneralAIMLRule(), GeneralWebRule(),
        UnknownRule(),
    ])
    FALLBACK_RULES.sort(key=lambda r: r.priority, reverse=True)
    return FALLBACK_RULES


async def classify_project(fingerprint: ProjectFingerprint) -> ClassificationResult:
    """执行三阶段分类流程。

    Returns:
        ClassificationResult(l1, l2, l3, confidence, method, reasoning)
    """
    # === Stage 1: 预筛 ===
    clues = await prefilter(fingerprint)
    logger.debug(f"预筛完成: suggested_l1={clues.get('suggested_l1', [])}")

    # === Stage 2: AI 分类 ===
    config = get_config()
    use_llm = config["classifier"].get("use_llm", True)

    llm_result = None
    if use_llm:
        llm_result = await classify_with_llm(fingerprint, clues)

    if llm_result:
        # === Stage 3: 校验 ===
        validation = await validate(llm_result, clues, fingerprint.frameworks)

        result = ClassificationResult(
            l1=llm_result["l1"],
            l2=llm_result.get("l2"),
            l3=llm_result.get("l3"),
            confidence=validation["adjusted_confidence"],
            method="llm",
            reasoning=llm_result.get("reasoning", ""),
        )

        if not validation["consistent"]:
            result.reasoning += f" [校验冲突: {'; '.join(validation['conflicts'])}]"

        logger.info(f"分类完成 (LLM): {result.l1}/{result.l2}/{result.l3} conf={result.confidence:.2f}")
        return result

    # === 降级: 规则模式 ===
    logger.info("LLM 分类不可用，降级为规则模式")
    return await _rule_classify(fingerprint)


async def _rule_classify(fingerprint: ProjectFingerprint) -> ClassificationResult:
    """纯规则分类（LLM 不可用时的降级路径）。"""
    rules = _get_fallback_rules()

    # 按优先级尝试每条规则
    for rule in rules:
        try:
            result = await rule.evaluate(fingerprint)
            if result and result.confidence >= 0.3:
                logger.info(f"规则匹配: {rule.__class__.__name__} → {result.l1}/{result.l2}")
                return result
        except Exception:
            logger.exception(f"规则 {rule.__class__.__name__} 执行异常")

    # 最终兜底
    return ClassificationResult(
        l1="other", l2="unknown", confidence=0.0, method="rule",
        reasoning="无法自动分类",
    )
