"""统一 LLM 客户端 — 支持 DeepSeek / Ollama / Claude。"""

from __future__ import annotations

import json as _json
import os
import re
import sys
from pathlib import Path

import httpx

from .utils.config import get_config
from .utils.logging import get_logger

logger = get_logger("llm")


def _get_project_root() -> Path:
    """获取项目根目录（兼容 PyInstaller 打包）。"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent.parent


def _load_persisted_config() -> dict:
    """读取 UI 保存的 LLM 配置（data/llm_config.json）。"""
    try:
        config_file = _get_project_root() / "data" / "llm_config.json"
        if config_file.exists():
            return _json.loads(config_file.read_text())
    except Exception:
        pass
    return {}


async def chat(
    prompt: str,
    system: str = "You are a helpful assistant.",
    temperature: float = 0.3,
    max_tokens: int = 512,
    model: str = "",
) -> str | None:
    """调用 LLM，根据 config 中的 provider 自动选择后端。
    model 参数可覆盖默认模型。"""
    config = get_config()
    cfg = config["classifier"]
    provider = cfg.get("llm_provider", "ollama")

    if provider == "deepseek":
        return await _call_deepseek(prompt, system, temperature, max_tokens, cfg, model=model)
    elif provider == "ollama":
        return await _call_ollama(prompt, system, temperature, max_tokens, cfg)
    elif provider == "claude":
        return await _call_claude(prompt, system, temperature, max_tokens, cfg)
    else:
        logger.warning(f"未知 LLM provider: {provider}")
        return None


async def chat_json(
    prompt: str,
    system: str = "You are a helpful assistant.",
    temperature: float = 0.1,
    max_tokens: int = 512,
) -> dict | None:
    """调用 LLM 并解析 JSON 响应。"""
    text = await chat(prompt, system, temperature, max_tokens)
    if not text:
        return None

    # 提取 JSON
    json_match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL)
    if json_match:
        text = json_match.group(1)
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        text = text[start:end + 1]

    try:
        return _json.loads(text)
    except _json.JSONDecodeError:
        # 尝试修复截断的 JSON（补全缺失的引号和括号）
        fixed = text.rstrip()
        if fixed and fixed[-1] not in ('}', ']'):
            # 补全缺失的闭合
            open_braces = fixed.count('{') - fixed.count('}')
            open_brackets = fixed.count('[') - fixed.count(']')
            if fixed[-1] not in ('"', ':', ','):
                fixed += '"'
            fixed += ']' * open_brackets + '}' * open_braces
        try:
            return _json.loads(fixed)
        except _json.JSONDecodeError:
            logger.warning(f"LLM JSON 解析失败: {text[:200]}")
            return None


# ── DeepSeek ──────────────────────────────────────────

async def _call_deepseek(prompt: str, system: str, temperature: float,
                          max_tokens: int, cfg: dict, model: str = "") -> str | None:
    # 优先用 UI 保存的 Key，其次环境变量
    persisted = _load_persisted_config()
    api_key = persisted.get("api_key") or os.environ.get("DEEPSEEK_API_KEY", "")
    if not api_key:
        logger.warning("未设置 DeepSeek API Key（请在设置页面配置）")
        return None

    if not model:
        model = cfg.get("deepseek_model", "deepseek-chat")
    base_url = cfg.get("deepseek_base_url") or persisted.get("base_url") or "https://api.deepseek.com"

    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(
                f"{base_url}/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()
    except httpx.HTTPStatusError as e:
        logger.error(f"DeepSeek API 错误: {e.response.status_code} {e.response.text[:200]}")
        return None
    except Exception as e:
        logger.warning(f"DeepSeek 调用失败: {e}")
        return None


# ── Ollama ────────────────────────────────────────────

async def _call_ollama(prompt: str, system: str, temperature: float,
                        max_tokens: int, cfg: dict) -> str | None:
    model = cfg.get("ollama_model", "llama3.1")
    base_url = cfg.get("ollama_base_url", "http://localhost:11434")

    # Ollama 的 prompt 需要把 system 加上
    full_prompt = f"System: {system}\n\nUser: {prompt}"

    try:
        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(
                f"{base_url}/api/generate",
                json={
                    "model": model, "prompt": full_prompt,
                    "stream": False,
                    "options": {"temperature": temperature, "num_predict": max_tokens},
                },
            )
            resp.raise_for_status()
            return resp.json().get("response", "").strip()
    except httpx.ConnectError:
        logger.warning("无法连接 Ollama 服务")
        return None
    except Exception as e:
        logger.warning(f"Ollama 调用失败: {e}")
        return None


# ── Claude ────────────────────────────────────────────

async def _call_claude(prompt: str, system: str, temperature: float,
                        max_tokens: int, cfg: dict) -> str | None:
    logger.warning("Claude API 尚未集成，请使用 deepseek 或 ollama")
    return None
