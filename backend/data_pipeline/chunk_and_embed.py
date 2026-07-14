"""
Chunk raw text files and upsert embeddings into pgvector.
Usage: python data_pipeline/chunk_and_embed.py --source gk_rf
"""
import argparse
import asyncio
import logging
from pathlib import Path

import asyncpg
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import get_settings
from services.embedder import Embedder

logger = logging.getLogger(__name__)

SOURCE_DIRS = {
    "gk_rf": Path("data/raw/gk_rf"),
    "plenum": Path("data/raw/plenum"),
    "sudact": Path("data/raw/sudact"),
    "constitution": Path("data/raw/constitution"),
}

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50
BATCH_SIZE = 64


async def upsert_chunks(pool: asyncpg.Pool, rows: list[tuple]) -> None:
    async with pool.acquire() as conn:
        await conn.executemany(
            """
            INSERT INTO legal_chunks (source, doc_id, article, chunk_text, embedding)
            VALUES ($1, $2, $3, $4, $5::vector)
            ON CONFLICT DO NOTHING
            """,
            rows,
        )


async def process_source(pool: asyncpg.Pool, source: str, directory: Path) -> None:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " "],
    )

    files = list(directory.glob("*.txt")) + list(directory.glob("*.md"))
    logger.info("Processing %d files from %s", len(files), directory)

    for file_path in files:
        text = file_path.read_text(encoding="utf-8", errors="ignore")
        chunks = splitter.split_text(text)
        logger.info("%s: %d chunks", file_path.name, len(chunks))

        for i in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[i : i + BATCH_SIZE]
            embeddings = Embedder.encode_batch(batch)
            rows = [
                (source, file_path.stem, None, chunk, f"[{','.join(str(x) for x in emb)}]")
                for chunk, emb in zip(batch, embeddings)
            ]
            await upsert_chunks(pool, rows)
            logger.info("Upserted batch %d/%d", i + len(batch), len(chunks))


async def main(sources: list[str]) -> None:
    settings = get_settings()
    pool = await asyncpg.create_pool(dsn=settings.postgres_dsn)

    for source in sources:
        directory = SOURCE_DIRS.get(source)
        if not directory or not directory.exists():
            logger.warning("Directory not found for source: %s", source)
            continue
        await process_source(pool, source, directory)

    await pool.close()
    logger.info("Done.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", nargs="+", default=list(SOURCE_DIRS.keys()))
    args = parser.parse_args()
    asyncio.run(main(args.source))
