import pytest
from unittest.mock import patch, MagicMock
from services.parser import parse_pdf, parse_text


def test_parse_text_valid():
    text = "А" * 100
    result = parse_text(text)
    assert result == text


def test_parse_text_too_short():
    with pytest.raises(ValueError, match="too short"):
        parse_text("кратко")


def test_parse_text_strips_whitespace():
    result = parse_text("  " + "А" * 100 + "  ")
    assert not result.startswith(" ")


@patch("services.parser._parse_with_pdfplumber", return_value="текст договора " * 20)
def test_parse_pdf_uses_pdfplumber_primary(mock_plumber):
    result = parse_pdf(b"fake pdf bytes")
    assert "текст договора" in result
    mock_plumber.assert_called_once()


@patch("services.parser._parse_with_pdfplumber", return_value="")
@patch("services.parser._parse_with_pymupdf", return_value="текст из pymupdf " * 10)
def test_parse_pdf_falls_back_to_pymupdf(mock_mupdf, mock_plumber):
    result = parse_pdf(b"fake pdf bytes", "test.pdf")
    assert "pymupdf" in result
    mock_mupdf.assert_called_once()


@patch("services.parser._parse_with_pdfplumber", return_value="")
@patch("services.parser._parse_with_pymupdf", return_value="")
def test_parse_pdf_raises_if_both_fail(mock_mupdf, mock_plumber):
    with pytest.raises(ValueError, match="Could not extract"):
        parse_pdf(b"corrupt", "bad.pdf")
