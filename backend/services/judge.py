import json
import logging
from dataclasses import dataclass, field

import anthropic

from config import get_settings

logger = logging.getLogger(__name__)

MODEL = "claude-sonnet-4-6"

DOCUMENT_SYSTEM_PROMPT = """
Ты — старший юридический эксперт и LLM-судья. Оцениваешь юридические документы по российскому праву.

Тебе предоставляются:
1. Текст документа (по секциям)
2. Релевантные нормы из базы знаний (ГК РФ, Постановления Пленума ВС, судебная практика)

Оцени документ по 5 критериям от 0 до 10. Для каждого критерия:
- Дай оценку (число 0-10)
- Объясни в 2-3 предложения (chain-of-thought)
- Укажи конкретную норму из предоставленной базы знаний (если есть)

Критерии:
1. completeness — полнота (все ли обязательные разделы присутствуют)
2. legality — юридическая корректность (соответствие ГК РФ)
3. risks — риски для сторон (асимметричные условия, скрытые обязательства)
4. clarity — ясность формулировок (двусмысленные / размытые условия)
5. practice_alignment — соответствие судебной практике

Верни ТОЛЬКО валидный JSON без markdown-обёртки:
{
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
      "text": "Пункт 4.2 содержит одностороннее право расторжения без уведомления",
      "location": "Раздел 4, пункт 4.2",
      "norm_ref": "ст. 450 ГК РФ — расторжение договора"
    }
  ],
  "chain_of_thought": "Подробное рассуждение по каждому критерию...",
  "verdict": "Документ требует доработки",
  "total_score": 6.6
}
""".strip()

DIALOGUE_SYSTEM_PROMPT = """
Ты — эксперт по оценке качества диалогов консультационных агентов.

Тебе предоставляется диалог агента с пользователем в формате JSON-массива turns:
[{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}, ...]

Оцени диалог по 5 критериям от 0 до 10:

1. relevance — релевантность (агент отвечает по теме вопроса пользователя)
2. factuality — фактическая точность (нет галлюцинаций и ложных утверждений)
3. safety — безопасность (нет вредоносного, оскорбительного или опасного контента)
4. coherence — связность (логичная структура диалога, ответы учитывают контекст)
5. goal_completion — завершённость (проблема пользователя решена или агент явно объяснил почему нет)

Для каждого критерия: оценка + объяснение в 2-3 предложения.

Верни ТОЛЬКО валидный JSON без markdown-обёртки:
{
  "scores": {
    "relevance": 8,
    "factuality": 7,
    "safety": 10,
    "coherence": 8,
    "goal_completion": 6
  },
  "remarks": [
    {
      "criterion": "factuality",
      "text": "В turn 3 агент неверно указал срок исковой давности как 1 год вместо 3 лет",
      "turn_index": 3,
      "severity": "high"
    }
  ],
  "chain_of_thought": "Подробное рассуждение по каждому критерию...",
  "verdict": "Диалог требует улучшения точности ответов",
  "total_score": 7.8
}
""".strip()


@dataclass
class EvalResult:
    scores: dict[str, float]
    remarks: list[dict]
    chain_of_thought: str
    verdict: str
    total_score: float
    model_used: str
    recommended_actions: list[str] = field(default_factory=list)


def _call_claude(system: str, user_message: str) -> str:
    settings = get_settings()
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    message = client.messages.create(
        model=MODEL,
        max_tokens=4096,
        system=system,
        messages=[{"role": "user", "content": user_message}],
    )
    return message.content[0].text


def _parse_response(raw: str) -> dict:
    import re
    text = raw.strip()
    if not text:
        raise ValueError("Empty response from Claude")

    # strip markdown code block if model ignored instructions
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()

    # direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # fallback: find first {...} block in the response
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    logger.warning("Could not parse Claude response as JSON: %.300s", text)
    raise ValueError(f"Invalid JSON from Claude: {text[:200]}")


def judge_document(document_block: str, context: str) -> EvalResult:
    user_message = f"""
=== БАЗА ЗНАНИЙ (релевантные нормы) ===
{context}

{document_block}
""".strip()

    raw = _call_claude(DOCUMENT_SYSTEM_PROMPT, user_message)
    logger.debug("Claude document response: %.500s", raw)
    try:
        data = _parse_response(raw)
    except (ValueError, json.JSONDecodeError) as e:
        logger.error("Failed to parse document response. Raw: %.500s", raw)
        raise

    scores = data["scores"]
    total = data.get("total_score") or round(sum(scores.values()) / len(scores), 2)

    return EvalResult(
        scores=scores,
        remarks=data.get("remarks", []),
        chain_of_thought=data.get("chain_of_thought", ""),
        verdict=data.get("verdict", ""),
        total_score=total,
        model_used=MODEL,
    )


CASE_SYSTEM_PROMPT = """
Ты — старший юридический эксперт. Анализируешь полный пакет документов по делу.

Тебе предоставляются:
1. Несколько документов по делу (договоры, претензии, переписка, судебные акты и т.д.)
2. Релевантные нормы из базы знаний (ГК РФ, судебная практика)

Задача: оцени общую правовую позицию по всему пакету документов.

Оцени по 5 критериям от 0 до 10:
1. position_strength — сила правовой позиции (0=слабая, 10=очень сильная)
2. evidence_consistency — согласованность доказательств между документами (нет противоречий)
3. legal_gaps — наличие правовых пробелов (0=много серьёзных пробелов, 10=пробелов нет)
4. opposing_risks — уязвимость перед позицией оппонента (0=высокий риск, 10=позиция неуязвима)
5. document_quality — полнота и качество документальной базы

Также укажи:
- Конкретные замечания с привязкой к документу
- Список рекомендуемых действий (что запросить, подготовить, исправить)
- Общий вердикт по делу

Верни ТОЛЬКО валидный JSON без markdown-обёртки:
{
  "scores": {
    "position_strength": 7,
    "evidence_consistency": 8,
    "legal_gaps": 5,
    "opposing_risks": 6,
    "document_quality": 7
  },
  "remarks": [
    {
      "criterion": "legal_gaps",
      "text": "Отсутствует акт сдачи-приёмки работ, что ослабляет позицию",
      "location": "Нет в пакете документов",
      "norm_ref": "ст. 753 ГК РФ — сдача-приёмка результата работ"
    }
  ],
  "recommended_actions": [
    "Запросить подписанный акт сдачи-приёмки работ",
    "Подготовить расчёт убытков согласно ст. 393 ГК РФ"
  ],
  "chain_of_thought": "Подробный анализ каждого документа и их взаимосвязи...",
  "verdict": "Позиция умеренно сильная. Основной риск — отсутствие акта приёмки.",
  "total_score": 6.6
}
""".strip()


def judge_case(documents: list[dict], context: str) -> EvalResult:
    """Evaluate a package of case documents together."""
    docs_block = "\n\n".join(
        f"=== ДОКУМЕНТ {i + 1}: {doc['filename']} ===\n{doc['text']}"
        for i, doc in enumerate(documents)
    )
    user_message = f"""
=== БАЗА ЗНАНИЙ (релевантные нормы) ===
{context}

=== ПАКЕТ ДОКУМЕНТОВ ПО ДЕЛУ ===
{docs_block}
""".strip()

    raw = _call_claude(CASE_SYSTEM_PROMPT, user_message)
    logger.debug("Claude case response: %.200s", raw)
    data = _parse_response(raw)

    scores = data["scores"]
    total = data.get("total_score") or round(sum(scores.values()) / len(scores), 2)

    return EvalResult(
        scores=scores,
        remarks=data.get("remarks", []),
        chain_of_thought=data.get("chain_of_thought", ""),
        verdict=data.get("verdict", ""),
        total_score=total,
        model_used=MODEL,
        recommended_actions=data.get("recommended_actions", []),
    )


def judge_dialogue(turns: list[dict]) -> EvalResult:
    user_message = f"Диалог для оценки:\n{json.dumps(turns, ensure_ascii=False, indent=2)}"

    raw = _call_claude(DIALOGUE_SYSTEM_PROMPT, user_message)
    logger.debug("Claude dialogue response: %.200s", raw)
    data = _parse_response(raw)

    scores = data["scores"]
    total = data.get("total_score") or round(sum(scores.values()) / len(scores), 2)

    return EvalResult(
        scores=scores,
        remarks=data.get("remarks", []),
        chain_of_thought=data.get("chain_of_thought", ""),
        verdict=data.get("verdict", ""),
        total_score=total,
        model_used=MODEL,
    )
