import logging
from db.postgres import get_pool
from services.embedder import Embedder
from config import get_settings

logger = logging.getLogger(__name__)


async def retrieve(query: str, top_k: int | None = None) -> list[dict]:
    """Vector similarity search in pgvector."""
    settings = get_settings()
    k = top_k or settings.top_k_retrieval
    embedding = Embedder.encode(query)
    # asyncpg requires vector as string: "[v1,v2,...]"
    embedding_str = "[" + ",".join(str(x) for x in embedding) + "]"

    pool = get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT
                source,
                doc_id,
                article,
                chunk_text,
                1 - (embedding <=> $1::vector) AS similarity
            FROM legal_chunks
            ORDER BY embedding <=> $1::vector
            LIMIT $2
            """,
            embedding_str,
            k,
        )

    results = [dict(row) for row in rows]
    logger.debug("Retrieved %d chunks for query: %.80s", len(results), query)
    return results


def format_context(chunks: list[dict]) -> str:
    """Format retrieved chunks for the LLM prompt."""
    if not chunks:
        return "Релевантные нормы не найдены."
    lines = []
    for i, chunk in enumerate(chunks, 1):
        ref = chunk.get("article") or chunk.get("doc_id") or "—"
        source = chunk.get("source", "")
        lines.append(f"[{i}] [{source.upper()} | {ref}]")
        lines.append(chunk["chunk_text"])
        lines.append("")
    return "\n".join(lines)
