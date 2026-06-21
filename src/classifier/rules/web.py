"""Web 开发分类规则（LLM 不可用时降级使用）。"""

from __future__ import annotations

from .base import ClassificationResult, Rule
from ...scanner.fingerprint import ProjectFingerprint


class ReactRule(Rule):
    priority = 100
    l1 = "web"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        deps_lower = [d.lower() for d in fp.dependencies]
        has_react = any("react" in d for d in deps_lower)
        has_next = any("next" in d and "next" != d for d in deps_lower)
        if has_next:
            return self._result(l2="fullstack", l3="nextjs", confidence=0.9,
                                reasoning="Next.js 全栈应用")
        if has_react:
            return self._result(l2="frontend", l3="react", confidence=0.9,
                                reasoning="React 前端应用")
        return None


class VueRule(Rule):
    priority = 95
    l1 = "web"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        deps_lower = [d.lower() for d in fp.dependencies]
        if any("vue" in d for d in deps_lower) or \
           any("Vue" in fw for fw in fp.frameworks):
            return self._result(l2="frontend", l3="vue", confidence=0.9,
                                reasoning="Vue 前端应用")
        return None


class FastAPIRule(Rule):
    priority = 90
    l1 = "web"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        deps_lower = [d.lower() for d in fp.dependencies]
        if any("fastapi" in d for d in deps_lower):
            return self._result(l2="backend", l3="fastapi", confidence=0.9,
                                reasoning="FastAPI 后端服务")
        return None


class DjangoRule(Rule):
    priority = 90
    l1 = "web"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        deps_lower = [d.lower() for d in fp.dependencies]
        if any("django" in d for d in deps_lower):
            return self._result(l2="backend", l3="flask-django", confidence=0.9,
                                reasoning="Django 后端应用")
        return None


class FlaskRule(Rule):
    priority = 85
    l1 = "web"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        deps_lower = [d.lower() for d in fp.dependencies]
        if any("flask" in d for d in deps_lower):
            return self._result(l2="backend", l3="flask-django", confidence=0.85,
                                reasoning="Flask 后端应用")
        return None


class ExpressRule(Rule):
    priority = 85
    l1 = "web"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        deps_lower = [d.lower() for d in fp.dependencies]
        if any("express" in d for d in deps_lower):
            return self._result(l2="backend", l3="express", confidence=0.85,
                                reasoning="Express 后端服务")
        return None


class GeneralWebRule(Rule):
    priority = 60
    l1 = "web"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        deps_lower = [d.lower() for d in fp.dependencies]
        if any("package.json" in kf.get("path", "") for kf in fp.key_files):
            web_kw = ["react", "vue", "angular", "svelte", "express", "koa",
                      "fastify", "next", "nuxt", "remix"]
            if any(any(kw in d for d in deps_lower) for kw in web_kw):
                return self._result(l2="frontend", confidence=0.5,
                                    reasoning="Web 前端工程")
        return None
