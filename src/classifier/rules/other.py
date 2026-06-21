"""兜底分类规则 — 无法匹配已知类型时降级使用。"""

from __future__ import annotations

from .base import ClassificationResult, Rule
from ...scanner.fingerprint import ProjectFingerprint


class SystemRule(Rule):
    priority = 70
    l1 = "system"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        c_count = fp.language_distribution.get("C", 0)
        total = sum(fp.language_distribution.values())
        if total > 0 and c_count / total > 0.5:
            has_kconfig = any("Kconfig" in kf.get("path", "") for kf in fp.key_files)
            if has_kconfig:
                return self._result(l2="linux-kernel", confidence=0.8, reasoning="Linux 内核工程")
            if "drivers" in [d.lower() for d in fp.key_directories]:
                return self._result(l2="driver", confidence=0.6, reasoning="驱动开发工程")
        return None


class ToolRule(Rule):
    priority = 40
    l1 = "tool"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        script = fp.language_distribution.get("Python", 0) + \
                 fp.language_distribution.get("Shell", 0) + \
                 fp.language_distribution.get("JavaScript", 0)
        total = sum(fp.language_distribution.values())
        if total > 0 and script / total > 0.5 and fp.total_files < 20:
            return self._result(l2="cli", confidence=0.4, reasoning="小型脚本/工具工程")
        return None


class LibraryRule(Rule):
    priority = 35
    l1 = "library"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        name_lower = fp.name.lower()
        if "lib" in name_lower or "sdk" in name_lower:
            lang = "python" if fp.language_distribution.get("Python", 0) > 0 else \
                   "c-cpp" if fp.language_distribution.get("C", 0) > 0 else "other-lang"
            return self._result(l2=lang, confidence=0.3, reasoning="可能是库/SDK 工程")
        return None


class UnknownRule(Rule):
    priority = 0
    l1 = "other"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        return self._result(l2="unknown", confidence=0.0, reasoning="无法自动分类")
