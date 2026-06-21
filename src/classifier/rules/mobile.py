"""移动开发分类规则（LLM 不可用时降级使用）。"""

from __future__ import annotations

from .base import ClassificationResult, Rule
from ...scanner.fingerprint import ProjectFingerprint


class FlutterRule(Rule):
    priority = 100
    l1 = "mobile"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        has_pubspec = any("pubspec" in kf.get("path", "") for kf in fp.key_files)
        deps_lower = [d.lower() for d in fp.dependencies]
        has_flutter = any("flutter" in d for d in deps_lower)
        if has_pubspec or has_flutter:
            return self._result(l2="flutter", confidence=0.9 if has_pubspec else 0.8,
                                reasoning="Flutter 移动应用")
        return None


class ReactNativeRule(Rule):
    priority = 95
    l1 = "mobile"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        deps_lower = [d.lower() for d in fp.dependencies]
        if any("react-native" in d for d in deps_lower):
            return self._result(l2="react-native", confidence=0.9,
                                reasoning="React Native 移动应用")
        return None


class AndroidRule(Rule):
    priority = 90
    l1 = "mobile"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        has_gradle = any("build.gradle" in kf.get("path", "") for kf in fp.key_files)
        lang_dist = fp.language_distribution
        has_java = lang_dist.get("Java", 0) > 0
        has_kotlin = lang_dist.get("Kotlin", 0) > 0
        if has_gradle and (has_java or has_kotlin):
            return self._result(l2="android", confidence=0.85,
                                reasoning="Android 应用")
        return None
