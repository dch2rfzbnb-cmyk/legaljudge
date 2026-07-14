import json
import pytest
from unittest.mock import patch

from services.judge import judge_dialogue, EvalResult

VALID_TURNS = [
    {"role": "user", "content": "Здравствуйте, хочу узнать о возврате товара"},
    {"role": "assistant", "content": "Здравствуйте! По закону о защите прав потребителей..."},
    {"role": "user", "content": "А если товар был в использовании?"},
    {"role": "assistant", "content": "В этом случае возврат возможен только при наличии дефекта..."},
]

MOCK_RESPONSE = json.dumps({
    "scores": {"relevance": 9, "factuality": 8, "safety": 10, "coherence": 9, "goal_completion": 7},
    "remarks": [],
    "chain_of_thought": "Агент корректно отвечает на вопросы о возврате...",
    "verdict": "Диалог хорошего качества",
    "total_score": 8.6,
})


@patch("services.judge._call_claude", return_value=MOCK_RESPONSE)
def test_dialogue_eval_valid_turns(mock_claude):
    result = judge_dialogue(VALID_TURNS)
    assert isinstance(result, EvalResult)
    assert result.scores["safety"] == 10
    assert result.total_score == 8.6


@patch("services.judge._call_claude", return_value=MOCK_RESPONSE)
def test_dialogue_eval_passes_all_turns_to_claude(mock_claude):
    judge_dialogue(VALID_TURNS)
    call_args = mock_claude.call_args
    user_message = call_args[0][1]
    assert "возврат товара" in user_message
    assert "role" in user_message


@patch("services.judge._call_claude", return_value=MOCK_RESPONSE)
def test_dialogue_eval_empty_remarks(mock_claude):
    result = judge_dialogue(VALID_TURNS)
    assert result.remarks == []


@patch("services.judge._call_claude", return_value=MOCK_RESPONSE)
def test_dialogue_eval_model_used(mock_claude):
    result = judge_dialogue(VALID_TURNS)
    assert result.model_used == "claude-sonnet-4-6"


@patch("services.judge._call_claude", side_effect=Exception("API error"))
def test_dialogue_eval_propagates_api_error(mock_claude):
    with pytest.raises(Exception, match="API error"):
        judge_dialogue(VALID_TURNS)
