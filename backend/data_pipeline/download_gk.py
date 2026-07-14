"""
Download ГК РФ PDF from gkodeksrf.ru and split into parts by text markers.
Usage: python data_pipeline/download_gk.py
"""
import asyncio
import logging
import re
from pathlib import Path

import httpx
import pdfplumber
import io

logger = logging.getLogger(__name__)

GK_PDF_URL = "https://gkodeksrf.ru/gkodeksrf.pdf"
OUTPUT_DIR = Path("data/raw/gk_rf")

PART_MARKERS = {
    "gk_rf_part1": r"ЧАСТЬ\s+ПЕРВАЯ",
    "gk_rf_part2": r"ЧАСТЬ\s+ВТОРАЯ",
    "gk_rf_part3": r"ЧАСТЬ\s+ТРЕТЬЯ",
    "gk_rf_part4": r"ЧАСТЬ\s+ЧЕТВЕРТАЯ",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}


def extract_text_from_pdf(data: bytes) -> str:
    logger.info("Extracting text from PDF (%d bytes)...", len(data))
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        pages = []
        for i, page in enumerate(pdf.pages):
            text = page.extract_text()
            if text:
                pages.append(text)
            if i % 50 == 0:
                logger.info("  Processed page %d/%d", i, len(pdf.pages))
    return "\n".join(pages)


def split_into_parts(full_text: str) -> dict[str, str]:
    """Split full text into 4 parts by ЧАСТЬ ПЕРВАЯ/ВТОРАЯ/etc markers."""
    parts = {}
    positions = {}

    for part_name, pattern in PART_MARKERS.items():
        m = re.search(pattern, full_text, re.IGNORECASE)
        if m:
            positions[part_name] = m.start()
            logger.info("Found %s at position %d", part_name, m.start())

    sorted_parts = sorted(positions.items(), key=lambda x: x[1])

    for i, (part_name, start) in enumerate(sorted_parts):
        end = sorted_parts[i + 1][1] if i + 1 < len(sorted_parts) else len(full_text)
        parts[part_name] = full_text[start:end]
        logger.info("Part %s: %d chars", part_name, len(parts[part_name]))

    return parts


async def download_and_split() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Check if already downloaded
    existing = list(OUTPUT_DIR.glob("gk_rf_part*.txt"))
    if len(existing) >= 4:
        logger.info("All parts already exist, skipping download.")
        return

    logger.info("Downloading ГК РФ PDF from %s ...", GK_PDF_URL)
    async with httpx.AsyncClient(timeout=120, headers=HEADERS) as client:
        response = await client.get(GK_PDF_URL, follow_redirects=True)
        response.raise_for_status()
        pdf_data = response.content

    logger.info("Downloaded %d bytes", len(pdf_data))

    full_text = extract_text_from_pdf(pdf_data)
    logger.info("Total text: %d chars", len(full_text))

    parts = split_into_parts(full_text)

    if not parts:
        logger.warning("Could not split into parts, saving as single file")
        (OUTPUT_DIR / "gk_rf_full.txt").write_text(full_text, encoding="utf-8")
        return

    for part_name, text in parts.items():
        out_path = OUTPUT_DIR / f"{part_name}.txt"
        out_path.write_text(text, encoding="utf-8")
        logger.info("Saved %s (%d chars)", out_path, len(text))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(download_and_split())
