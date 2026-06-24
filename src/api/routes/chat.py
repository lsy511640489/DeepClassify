"""AI 聊天 + 工程推荐路由。"""

from __future__ import annotations

import os

import httpx
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ...llm_client import chat as llm_chat
from ...rag_engine.retriever import search as rag_search

router = APIRouter(prefix="/chat", tags=["chat"])


# Global LLM config override (set via /system/llm-config)
import json as _json
import sys as _sys
from pathlib import Path as _Path

if getattr(_sys, "frozen", False):
    _PROJECT_ROOT = _Path(_sys.executable).resolve().parent
else:
    _PROJECT_ROOT = _Path(__file__).parent.parent.parent.parent

_CONFIG_FILE = _PROJECT_ROOT / "data" / "llm_config.json"
_llm_config: dict = {}


def _load_persisted_config() -> dict:
    try:
        if _CONFIG_FILE.exists():
            return _json.loads(_CONFIG_FILE.read_text())
    except Exception:
        pass
    return {}


_llm_config = _load_persisted_config()


class ChatRequest(BaseModel):
    message: str


class RecommendedProject(BaseModel):
    name: str
    url: str = ""
    description: str = ""
    source: str = "local"  # local | external


class ChatResponse(BaseModel):
    reply: str
    recommendations: list[RecommendedProject] = []


@router.post("", response_model=ChatResponse)
async def chat_endpoint(req: ChatRequest):
    """AI 对话 + 工程推荐：搜索本地 + LLM 推荐外部开源项目。"""
    msg = req.message.strip()
    if not msg:
        return ChatResponse(reply="请输入你想找的工程描述。")

    # 1. 搜索本地工程
    local_results = await rag_search(msg, top_k=5)
    seen_ids: set[str] = set()
    recommendations: list[RecommendedProject] = []
    local_context_parts: list[str] = []

    for r in local_results:
        pid = r.get("project_id", "")
        name = r.get("project_name", "")
        if pid and pid not in seen_ids and name:
            seen_ids.add(pid)
            chunks = r.get("matched_chunks", [])
            desc = chunks[0]["text"][:200] if chunks else ""
            recommendations.append(RecommendedProject(
                name=name,
                url=f"deepclassify://project/{pid}",
                description=desc,
                source="local",
            ))
            # 构建详细的上下文（包含匹配片段的实际内容）
            score = r.get("best_score", 0)
            source_label = r.get("source", "semantic")
            chunk_texts = []
            for i, c in enumerate(chunks):
                section = c.get("section", "")
                text = c.get("text", "")
                header = f"  [{section}] " if section else "  "
                chunk_texts.append(f"{header}{text[:300]}")
            local_context_parts.append(
                f"### {name} (匹配度: {score:.0%}, 来源: {source_label})\n"
                + "\n".join(chunk_texts)
            )

    # 2. 构建富含上下文的 prompt
    local_context = "\n\n".join(local_context_parts) if local_context_parts else "（本地无匹配工程）"

    prompt = f"""用户正在寻找："{msg}"

【本地知识库检索结果 — 以下是从本地已索引工程中匹配到的实际内容】

{local_context}

【你的任务】
请基于上述本地检索到的实际内容来回答用户：
1. 如果本地有匹配的工程，介绍它们是什么、做什么的（依据上面提供的实际文档内容，不要编造）
2. 清晰标注哪些信息来自本地知识库
3. 如果本地结果不满足用户需求，可以额外推荐 2-3 个相关的知名开源项目（GitHub 链接），但要明确标注为「外部推荐」
4. 使用 Markdown 格式组织回复"""

    try:
        reply = await llm_chat(prompt, system="你是工程推荐助手，帮用户找到合适的代码工程。请严格基于提供的检索内容回答，不要编造本地工程的信息。", temperature=0.5, max_tokens=2048)
        if not reply:
            reply = _fallback_reply(local_context_parts, msg)
    except Exception:
        reply = _fallback_reply(local_context_parts, msg)

    return ChatResponse(reply=reply, recommendations=recommendations)


def _fallback_reply(context_parts: list[str], query: str) -> str:
    if context_parts:
        return f"根据你的需求「{query}」，我在本地找到以下相关工程：\n" + "\n".join(context_parts)
    return f"抱歉，本地没有找到与「{query}」匹配的工程。请尝试其他关键词，或先注册更多工程。"


def get_llm_config() -> dict:
    """获取当前 LLM 配置（全局覆盖 + 环境变量兜底）。"""
    return _llm_config


def set_llm_config(cfg: dict) -> None:
    """设置 LLM 配置覆盖并持久化。"""
    _llm_config.clear()
    _llm_config.update(cfg)
    try:
        _CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        _CONFIG_FILE.write_text(_json.dumps(cfg, ensure_ascii=False, indent=2))
    except Exception:
        pass


@router.post("/stream")
async def chat_stream(req: ChatRequest):
    """流式 AI 聊天 — SSE 逐 token 返回。"""
    msg = req.message.strip()
    if not msg:
        return StreamingResponse(
            _empty_stream("请输入你想找的工程描述。"),
            media_type="text/event-stream")

    # RAG 搜索本地工程
    local_results = await rag_search(msg, top_k=5)
    seen: set[str] = set()
    context_parts: list[str] = []

    for r in (local_results or []):
        name = r.get("project_name", "")
        if name and name not in seen:
            seen.add(name)
            score = r.get("best_score", 0)
            source_label = r.get("source", "semantic")
            chunks = r.get("matched_chunks", [])
            chunk_texts = []
            for c in chunks:
                section = c.get("section", "")
                text = c.get("text", "")
                header = f"  [{section}] " if section else "  "
                chunk_texts.append(f"{header}{text[:300]}")
            context_parts.append(
                f"### {name} (匹配度: {score:.0%}, 来源: {source_label})\n"
                + "\n".join(chunk_texts)
            )

    # 关键词兜底
    if len(context_parts) < 3:
        try:
            from ...storage.database import get_session_factory
            from sqlalchemy import text
            factory = get_session_factory()
            async with factory() as session:
                keywords = [kw for kw in msg.split() if len(kw) >= 2]
                for kw in keywords[:3]:
                    result = await session.execute(
                        text(
                            "SELECT DISTINCT p.name FROM projects p "
                            "WHERE p.name LIKE :q OR p.id IN ("
                            "  SELECT sc.project_id FROM search_chunks sc "
                            "  WHERE sc.chunk_text LIKE :q2"
                            ") LIMIT 5"
                        ),
                        {"q": f"%{kw}%", "q2": f"%{kw}%"},
                    )
                    for row in result.fetchall():
                        pname = row[0]
                        if pname and pname not in seen:
                            seen.add(pname)
                            context_parts.append(f"### {pname}\n  （关键词匹配，无详细内容）")
                            if len(context_parts) >= 8:
                                break
                    if len(context_parts) >= 8:
                        break
        except Exception:
            pass

    local_context = "\n\n".join(context_parts) if context_parts else "（本地无匹配工程）"

    prompt = f"""用户问题：「{msg}」

【本地知识库检索结果 — 以下是从本地已索引工程中匹配到的实际内容】

{local_context}

【你的任务】
请基于上述本地检索到的实际内容来回答用户：
1. 如果本地有匹配的工程，介绍它们是什么、做什么的（依据上面提供的实际文档内容）
2. 清晰标注哪些信息来自本地知识库，哪些是外部推荐
3. 如果本地结果不足以满足用户需求，可以额外推荐相关的知名开源项目（含 GitHub 链接），标注为「外部推荐」
4. 使用 Markdown 格式组织回复，用小标题、列表、代码块增强可读性
5. 回复要完整丰富，不要只回一两句话"""

    async def token_stream():
        api_key = _llm_config.get("api_key") or os.environ.get("DEEPSEEK_API_KEY", "")
        if not api_key:
            yield "data: 请先在设置中配置 API Key\n\n"
            yield "data: [DONE]\n\n"
            return

        base_url = _llm_config.get("base_url") or "https://api.deepseek.com"
        model = _llm_config.get("model") or "deepseek-chat"

        async with httpx.AsyncClient(timeout=120.0) as client:
            try:
                async with client.stream(
                    "POST",
                    f"{base_url}/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": model,
                        "messages": [
                            {"role": "system", "content": "你是工程推荐助手，用中文回复。请严格基于提供的本地检索内容回答，不要编造本地工程的信息。回复要完整丰富。"},
                            {"role": "user", "content": prompt},
                        ],
                        "temperature": 0.5,
                        "max_tokens": 2048,
                        "stream": True,
                    },
                ) as resp:
                    if resp.status_code != 200:
                        body = await resp.aread()
                        yield f"data: [ERROR] API {resp.status_code}: {body.decode()[:200]}\n\n"
                        yield "data: [DONE]\n\n"
                        return

                    buffer = ""
                    async for text in resp.aiter_text():
                        buffer += text
                        while "\n" in buffer:
                            line, buffer = buffer.split("\n", 1)
                            line = line.strip()
                            if not line:
                                continue
                            if line.startswith("data: "):
                                data = line[6:].strip()
                                if data == "[DONE]":
                                    break
                                import json
                                try:
                                    chunk = json.loads(data)
                                    choices = chunk.get("choices", [])
                                    if choices:
                                        delta = choices[0].get("delta", {})
                                        reasoning = delta.get("reasoning_content", "")
                                        content = delta.get("content", "")
                                        if reasoning:
                                            yield f"data: [R]{reasoning}\n\n"
                                        if content:
                                            yield f"data: {content}\n\n"
                                except Exception:
                                    pass
            except httpx.RemoteProtocolError:
                yield "data: [ERROR] API连接中断，请检查Key和网络\n\n"
            except httpx.HTTPStatusError as e:
                yield f"data: [ERROR] API返回错误 {e.response.status_code}\n\n"
            except Exception as e:
                yield f"data: [ERROR] {type(e).__name__}: {str(e)[:100]}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(token_stream(), media_type="text/event-stream")


async def _empty_stream(msg: str):
    yield f"data: {msg}\n\n"
    yield "data: [DONE]\n\n"
