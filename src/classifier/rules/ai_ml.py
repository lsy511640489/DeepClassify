"""AI/ML 分类规则（LLM 不可用时降级使用）。"""

from __future__ import annotations

from .base import ClassificationResult, Rule
from ...scanner.fingerprint import ProjectFingerprint


class LangChainRule(Rule):
    priority = 100
    l1 = "ai-ml"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        deps_lower = [d.lower() for d in fp.dependencies]
        has_langchain = any("langchain" in d for d in deps_lower) or \
                        any("LangChain" in fw for fw in fp.frameworks)
        has_langgraph = any("langgraph" in d for d in deps_lower)
        has_crewai = any("crewai" in d for d in deps_lower)

        if has_langchain or has_langgraph or has_crewai:
            l2 = "agent"
            if has_langgraph:
                l2 = "agent"
                l3 = "langgraph"
            elif has_crewai:
                l2 = "agent"
                l3 = "multi-agent"
            else:
                l2 = "agent"
                l3 = "langchain"
            return self._result(l2=l2, l3=l3, confidence=0.9,
                                reasoning="AI Agent 工程")
        return None


class PyTorchRule(Rule):
    priority = 90
    l1 = "ai-ml"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        deps_lower = [d.lower() for d in fp.dependencies]
        has_torch = any("torch" in d and "pytorch" not in d for d in deps_lower)
        has_transformers = any("transformers" in d for d in deps_lower)
        if has_torch:
            l2 = "training-pipeline"
            if has_transformers:
                l2 = "llm"
                l3 = "fine-tuning"
            return self._result(l2=l2, confidence=0.85, reasoning="PyTorch ML 工程")
        return None


class TensorFlowRule(Rule):
    priority = 85
    l1 = "ai-ml"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        deps_lower = [d.lower() for d in fp.dependencies]
        if any("tensorflow" in d for d in deps_lower) or \
           any("TensorFlow" in fw for fw in fp.frameworks):
            return self._result(l2="training-pipeline", confidence=0.85,
                                reasoning="TensorFlow ML 工程")
        return None


class GeneralAIMLRule(Rule):
    priority = 60
    l1 = "ai-ml"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        # Python 为主 + ML 相关依赖
        lang_dist = fp.language_distribution
        if not lang_dist:
            return None
        python_count = lang_dist.get("Python", 0)
        total = sum(lang_dist.values())
        if total > 0 and python_count / total > 0.5:
            # 检查是否有 AI 关键词
            deps_lower = [d.lower() for d in fp.dependencies]
            ai_kw = ["openai", "anthropic", "claude", "gpt", "llm", "embedding",
                     "rag", "vector", "chroma", "pinecone", "model", "train",
                     "inference", "agent", "nlp", "transformer"]
            matches = [kw for kw in ai_kw if any(kw in d for d in deps_lower)]
            if matches:
                return self._result(l2="llm", confidence=0.5,
                                    reasoning=f"包含 AI 相关依赖: {', '.join(matches[:5])}")
        return None
