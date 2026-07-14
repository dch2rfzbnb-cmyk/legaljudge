import json
import logging
from dataclasses import dataclass

from temporalio import activity

from services.parser import parse_pdf, parse_text
from services.segmenter import segment_document
from services.embedder import Embedder
from services.retriever import retrieve, format_context
from services.judge import judge_document, judge_dialogue, judge_case, EvalResult
from services.cache import Cache, hash_document
from services.storage import upload_document
from db.clickhouse import log_evaluation
from kafka.producer import publish_eval_completed

logger = logging.getLogger(__name__)


@dataclass
class ParseInput:
    content: bytes | None
    text: str | None
    filename: str


@dataclass
class EvalInput:
    task_id: str
    doc_hash: str
    doc_name: str
    text: str
    eval_type: str  # 'document' | 'dialogue'
    turns: list[dict] | None = None  # for dialogue


@activity.defn
async def parse_document_activity(inp: ParseInput) -> tuple[str, str]:
    """Returns (text, doc_hash)."""
    if inp.content:
        text = parse_pdf(inp.content, inp.filename)
        doc_hash = hash_document(inp.content)
    else:
        text = parse_text(inp.text or "")
        doc_hash = hash_document(text)
    return text, doc_hash


@activity.defn
async def upload_document_activity(doc_hash: str, filename: str, content: bytes) -> str:
    return await upload_document(doc_hash, filename, content)


@activity.defn
async def embed_and_retrieve_activity(query: str) -> list[dict]:
    return await retrieve(query)


@activity.defn
async def judge_document_activity(inp: EvalInput) -> dict:
    cached = await Cache.get(f"doc:{inp.doc_hash}")
    if cached:
        logger.info("Cache hit for doc_hash=%s", inp.doc_hash)
        return cached

    segments = segment_document(inp.text)
    chunks = await retrieve(inp.text[:500])
    context = format_context(chunks)
    result: EvalResult = judge_document(segments.to_prompt_block(), context)
    data = result.__dict__
    await Cache.set(f"doc:{inp.doc_hash}", data)
    return data


@activity.defn
async def judge_dialogue_activity(inp: EvalInput) -> dict:
    turns = inp.turns or []
    result: EvalResult = judge_dialogue(turns)
    return result.__dict__


@dataclass
class CaseInput:
    task_id: str
    documents: list[dict]  # [{"filename": "...", "text": "..."}]


@activity.defn
async def judge_case_activity(inp: CaseInput) -> dict:
    combined_query = " ".join(doc["text"][:300] for doc in inp.documents)
    chunks = await retrieve(combined_query[:500])
    context = format_context(chunks)
    result: EvalResult = judge_case(inp.documents, context)
    return result.__dict__


@activity.defn
async def log_and_publish_activity(task_id: str, eval_type: str, inp: EvalInput, result: dict) -> None:
    log_evaluation(
        doc_hash=inp.doc_hash,
        doc_name=inp.doc_name,
        eval_type=eval_type,
        scores=json.dumps(result["scores"], ensure_ascii=False),
        remarks=json.dumps(result["remarks"], ensure_ascii=False),
        cot=result["chain_of_thought"],
        verdict=result["verdict"],
        total_score=result["total_score"],
        model_used=result["model_used"],
    )
    await publish_eval_completed(
        task_id=task_id,
        eval_type=eval_type,
        doc_hash=inp.doc_hash,
        total_score=result["total_score"],
        verdict=result["verdict"],
    )
    await Cache.set_result(task_id, result)
