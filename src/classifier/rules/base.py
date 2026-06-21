"""分类规则基类。"""

from __future__ import annotations

from dataclasses import dataclass, field

from ...scanner.fingerprint import ProjectFingerprint


@dataclass
class ClassificationResult:
    l1: str
    l2: str | None = None
    l3: str | None = None
    confidence: float = 0.0
    method: str = "rule"
    reasoning: str = ""


class Rule:
    """分类规则基类 — 每个子类实现一种工程类型的判定逻辑。"""

    priority: int = 0  # 数字越大越优先
    l1: str = "other"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        """评估此规则是否匹配。返回 ClassificationResult 或 None。"""
        raise NotImplementedError

    def _result(self, l2: str | None = None, l3: str | None = None,
                confidence: float = 0.9, reasoning: str = "") -> ClassificationResult:
        return ClassificationResult(
            l1=self.l1,
            l2=l2,
            l3=l3,
            confidence=confidence,
            method="rule",
            reasoning=reasoning,
        )
