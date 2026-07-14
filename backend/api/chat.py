import json
import uuid
import logging
from typing import Annotated, AsyncGenerator

from fastapi import APIRouter, File, UploadFile, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

import anthropic

from config import get_settings
from services.cache import Cache
from services.parser import parse_pdf, parse_docx
from services.retriever import retrieve, format_context

router = APIRouter()
logger = logging.getLogger(__name__)

SESSION_TTL = 3600 * 4  # 4 hours
MODEL = "claude-sonnet-4-6"
MAX_HISTORY_TURNS = 20  # last N turns kept in context

CHAT_SYSTEM_BASE = """Ты — юридический ассистент по российскому праву. Помогаешь пользователям разобраться в правовой ситуации, составить процессуальные документы и понять свои права.

Правила:
1. Отвечай на русском языке, структурированно, используй markdown (заголовки ##, жирный **текст**, списки)
2. Ссылайся только на нормы, которые есть в разделе БАЗА ЗНАНИЙ — не придумывай статьи
3. Если нужной нормы нет в базе знаний — честно скажи об этом
4. Юридические термины объясняй при первом употреблении
5. При составлении документов используй структуру: шапка → фактические обстоятельства → правовое обоснование со ссылками → просительная часть

Если просят составить документ (возражения, объяснения, претензию, ходатайство, отзыв) — составляй полный текст, пригодный для подачи в суд или направления контрагенту.""".strip()


async def _get_session(session_id: str) -> dict:
    data = await Cache.get(f"chat:session:{session_id}")
    if data is None:
        raise HTTPException(status_code=404, detail="Session not found or expired")
    return data


async def _save_session(session_id: str, data: dict) -> None:
    client = Cache._client()
    await client.setex(f"chat:session:{session_id}", SESSION_TTL, json.dumps(data))


@router.post("/session")
async def create_session(
    files: Annotated[list[UploadFile], File()] = [],
):
    """Create a chat session, optionally uploading documents as context."""
    session_id = str(uuid.uuid4())
    documents = []

    for file in files:
        raw = await file.read()
        filename = file.filename or "document"
        is_pdf = filename.lower().endswith(".pdf") or file.content_type == "application/pdf"
        is_docx = filename.lower().endswith(".docx")
        try:
            if is_pdf:
                text = parse_pdf(raw, filename)
            elif is_docx:
                text = parse_docx(raw, filename)
            else:
                text = raw.decode("utf-8", errors="replace").strip()
                if len(text) < 10:
                    raise ValueError("File is empty")
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Cannot parse {filename}: {e}")

        documents.append({"filename": filename, "text": text})
        logger.info("Session %s: loaded document %s (%d chars)", session_id, filename, len(text))

    session: dict = {"documents": documents, "history": []}
    await _save_session(session_id, session)
    return {"session_id": session_id, "documents": [d["filename"] for d in documents]}


class MessageRequest(BaseModel):
    session_id: str
    content: str


@router.post("/message")
async def send_message(body: MessageRequest):
    """Send a message and receive a streaming SSE response."""
    if not body.content.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    session = await _get_session(body.session_id)

    # RAG retrieval based on user message
    try:
        chunks = await retrieve(body.content[:600])
        rag_context = format_context(chunks)
    except Exception as e:
        logger.warning("RAG retrieval failed: %s", e)
        rag_context = "База знаний недоступна."

    # Build system prompt with RAG + documents
    docs = session.get("documents", [])
    docs_block = ""
    if docs:
        parts = []
        for d in docs:
            # Limit each doc to 4000 chars to avoid context overflow
            text = d["text"][:4000]
            if len(d["text"]) > 4000:
                text += "\n[... документ обрезан для экономии контекста ...]"
            parts.append(f"--- {d['filename']} ---\n{text}")
        docs_block = "\n\n=== ДОКУМЕНТЫ КЛИЕНТА ===\n" + "\n\n".join(parts)

    system = f"{CHAT_SYSTEM_BASE}\n\n=== БАЗА ЗНАНИЙ (нормы права) ===\n{rag_context}{docs_block}"

    # Build messages with history
    history = session.get("history", [])[-MAX_HISTORY_TURNS * 2:]  # pairs
    messages = history + [{"role": "user", "content": body.content}]

    async def stream() -> AsyncGenerator[str, None]:
        settings = get_settings()
        client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        full_response = ""

        try:
            async with client.messages.stream(
                model=MODEL,
                max_tokens=4096,
                system=system,
                messages=messages,
            ) as s:
                async for text in s.text_stream:
                    full_response += text
                    yield f"data: {json.dumps({'type': 'token', 'content': text}, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.error("Claude streaming error: %s", e)
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"
            return

        # Persist updated history
        new_history = history + [
            {"role": "user", "content": body.content},
            {"role": "assistant", "content": full_response},
        ]
        session["history"] = new_history
        await _save_session(body.session_id, session)

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/session/{session_id}")
async def get_session(session_id: str):
    """Return session info (documents list + message history)."""
    session = await _get_session(session_id)
    return {
        "session_id": session_id,
        "documents": [d["filename"] for d in session.get("documents", [])],
        "history": session.get("history", []),
    }


@router.delete("/session/{session_id}")
async def delete_session(session_id: str):
    await Cache._client().delete(f"chat:session:{session_id}")
    return {"ok": True}
