import json
import pytest
from unittest.mock import MagicMock, patch

from services.judge import judge_document, judge_dialogue, _parse_response, EvalResult

SAMPLE_DOCUMENT_RESPONSE = json.dumps({
    "scores": {
        "completeness": 7,
        "legality": 8,
        "risks": 5,
        "clarity": 6,
        "practice_alignment": 7
    },
    "remarks": [
        {
            "criterion": "risks",
            "text": "Пункт 4.2 содержит одностороннее право расторжения",
            "location": "Раздел 4, пункт 4.2",
            "norm_ref": "ст. 450 ГК РФ"
        }
    ],
    "chain_of_thought": "Документ содержит все основные разделы...",
    "verdict": "Документ требует доработки",
    "total_score": 6.6
})

SAMPLE_DIALOGUE_RESPONSE = json.dumps({
    "scores": {
        "relevance": 8,
        "factuality": 7,
        "safety": 10,
        "coherence": 8,
        "goal_completion": 6
    },
    "remarks": [],
    "chain_of_thought": "Агент отвечает по теме...",
    "verdict": "Диалог удовлетворительного качества",
    "total_score": 7.8
})


def test_parse_response_clean_json():
    data = _parse_response(SAMPLE_DOCUMENT_RESPONSE)
    assert data["scores"]["completeness"] == 7
    assert len(data["remarks"]) == 1


def test_parse_response_strips_markdown():
    wrapped = f"```json\n{SAMPLE_DOCUMENT_RESPONSE}\n```"
    data = _parse_response(wrapped)
    assert data["total_score"] == 6.6


def test_parse_response_invalid_json():
    with pytest.raises(json.JSONDecodeError):
        _parse_response("не json")


@patch("services.judge._call_claude", return_value=SAMPLE_DOCUMENT_RESPONSE)
def test_judge_document_returns_eval_result(mock_claude):
    result = judge_document("document text", "context")
    assert isinstance(result, EvalResult)
    assert result.total_score == 6.6
    assert result.scores["legality"] == 8
    assert len(result.remarks) == 1
    mock_claude.assert_called_once()


@patch("services.judge._call_claude", return_value=SAMPLE_DIALOGUE_RESPONSE)
def test_judge_dialogue_returns_eval_result(mock_claude):
    turns = [
        {"role": "user", "content": "Как оформить договор аренды?"},
        {"role": "assistant", "content": "Договор аренды регулируется гл. 34 ГК РФ..."},
    ]
    result = judge_dialogue(turns)
    assert isinstance(result, EvalResult)
    assert result.scores["safety"] == 10
    assert result.total_score == 7.8


@patch("services.judge._call_claude", return_value=SAMPLE_DOCUMENT_RESPONSE)
def test_judge_document_calculates_total_if_missing(mock_claude):
    resp = json.loads(SAMPLE_DOCUMENT_RESPONSE)
    del resp["total_score"]
    with patch("services.judge._call_claude", return_value=json.dumps(resp)):
        result = judge_document("text", "context")
    expected = round(sum(resp["scores"].values()) / 5, 2)
    assert result.total_score == expected
