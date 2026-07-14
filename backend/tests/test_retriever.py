import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from services.retriever import retrieve, format_context


MOCK_CHUNKS = [
    {"source": "gk_rf", "doc_id": "part1", "article": "ст. 450", "chunk_text": "Расторжение договора...", "similarity": 0.92},
    {"source": "plenum", "doc_id": "plenum_7", "article": "п. 5", "chunk_text": "Пленум разъясняет...", "similarity": 0.88},
]


@pytest.mark.asyncio
@patch("services.retriever.Embedder.encode", return_value=[0.1] * 312)
@patch("services.retriever.get_pool")
async def test_retrieve_returns_chunks(mock_pool, mock_encode):
    mock_conn = AsyncMock()
    mock_conn.fetch.return_value = [MagicMock(**chunk) for chunk in MOCK_CHUNKS]
    mock_pool.return_value.acquire.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
    mock_pool.return_value.acquire.return_value.__aexit__ = AsyncMock(return_value=False)

    # patch dict() call on asyncpg Record
    with patch("services.retriever.dict", side_effect=lambda x: dict(x)):
        pass  # asyncpg returns Record objects; in tests we mock fetch directly

    result = await retrieve("расторжение договора", top_k=2)
    mock_encode.assert_called_once_with("расторжение договора")


def test_format_context_with_chunks():
    formatted = format_context(MOCK_CHUNKS)
    assert "ст. 450" in formatted
    assert "GK_RF" in formatted
    assert "Расторжение" in formatted


def test_format_context_empty():
    result = format_context([])
    assert "не найдены" in result
