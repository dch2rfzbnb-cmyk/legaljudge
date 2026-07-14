import hashlib
import uuid
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from temporalio.client import Client

from config import get_settings
from services.parser import parse_pdf, parse_docx
from temporal.workflows import DocumentEvaluationWorkflow, DialogueEvaluationWorkflow, CaseEvaluationWorkflow

router = APIRouter()


class DialogueTurn(BaseModel):
    role: str  # 'user' | 'assistant'
    content: str


class DialogueEvalRequest(BaseModel):
    turns: list[DialogueTurn]
    dialogue_id: str | None = None


async def _get_temporal_client() -> Client:
    settings = get_settings()
    return await Client.connect(settings.temporal_host, namespace=settings.temporal_namespace)


@router.post("/document")
async def evaluate_document(
    file: Annotated[UploadFile | None, File()] = None,
    text: Annotated[str | None, Form()] = None,
):
    """Evaluate a legal document (PDF or plain text)."""
    if file is None and not text:
        raise HTTPException(status_code=400, detail="Provide either 'file' (PDF) or 'text'")

    settings = get_settings()
    content: bytes | None = None
    filename = "document.txt"

    if file:
        if file.size and file.size > settings.max_doc_size_mb * 1024 * 1024:
            raise HTTPException(status_code=413, detail="File too large")
        raw = await file.read()
        filename = file.filename or "document.pdf"
        is_pdf = filename.lower().endswith(".pdf") or file.content_type == "application/pdf"
        is_docx = filename.lower().endswith(".docx")
        if is_pdf:
            content = raw
        elif is_docx:
            text = parse_docx(raw, filename)
        else:
            # .txt / .md — decode and pass as text
            text = raw.decode("utf-8", errors="replace")

    task_id = str(uuid.uuid4())
    client = await _get_temporal_client()

    await client.start_workflow(
        DocumentEvaluationWorkflow.run,
        args=[task_id, filename, content, text],
        id=task_id,
        task_queue="legaljudge-queue",
    )

    return {"task_id": task_id, "status": "processing"}


@router.post("/case")
async def evaluate_case(
    files: Annotated[list[UploadFile], File()] = [],
):
    """Evaluate a package of documents as a single case."""
    if not files:
        raise HTTPException(status_code=400, detail="Provide at least one file")

    settings = get_settings()
    documents = []

    for file in files:
        if file.size and file.size > settings.max_doc_size_mb * 1024 * 1024:
            raise HTTPException(status_code=413, detail=f"File {file.filename} too large")

        raw = await file.read()
        filename = file.filename or "document"
        is_pdf = filename.lower().endswith(".pdf") or file.content_type == "application/pdf"
        is_docx = filename.lower().endswith(".docx")

        if is_pdf:
            text = parse_pdf(raw, filename)
        elif is_docx:
            text = parse_docx(raw, filename)
        else:
            text = raw.decode("utf-8", errors="replace").strip()
            if len(text) < 20:
                raise HTTPException(status_code=400, detail=f"File {filename} is too short")

        documents.append({"filename": filename, "text": text})

    task_id = str(uuid.uuid4())
    client = await _get_temporal_client()

    await client.start_workflow(
        CaseEvaluationWorkflow.run,
        args=[task_id, documents],
        id=task_id,
        task_queue="legaljudge-queue",
    )

    return {"task_id": task_id, "status": "processing"}


@router.post("/dialogue")
async def evaluate_dialogue(body: DialogueEvalRequest):
    """Evaluate an agent dialogue (list of turns)."""
    if len(body.turns) < 2:
        raise HTTPException(status_code=400, detail="Dialogue must have at least 2 turns")

    turns = [t.model_dump() for t in body.turns]
    dialogue_id = body.dialogue_id or hashlib.sha256(
        str(turns).encode()
    ).hexdigest()[:16]

    task_id = str(uuid.uuid4())
    client = await _get_temporal_client()

    await client.start_workflow(
        DialogueEvaluationWorkflow.run,
        args=[task_id, turns, dialogue_id],
        id=task_id,
        task_queue="legaljudge-queue",
    )

    return {"task_id": task_id, "status": "processing"}
