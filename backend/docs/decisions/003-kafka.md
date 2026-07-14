# ADR-003: Kafka для event streaming результатов оценки

## Статус
Принято

## Контекст

После завершения оценки нужно уведомить downstream системы:
- дашборд метрик (real-time обновление)
- будущий модуль мониторинга качества агентов
- возможная интеграция с CI/CD (fail build если quality score < threshold)

## Решение

Kafka topic `eval.completed` — publish event после каждой успешной оценки.

Почему Kafka, а не просто Temporal + Postgres polling:
- **Decoupling**: producers и consumers не знают друг о друге
- **Fan-out**: несколько consumer groups могут читать один topic независимо
- **Stack alignment**: Kafka — ключевой компонент стека Ozon (стриминг диалогов агентов)
- **Real-time**: latency publish ~ms, polling Postgres — секунды

Event schema:
```json
{
  "task_id": "uuid",
  "eval_type": "document|dialogue",
  "doc_hash": "sha256",
  "total_score": 7.5,
  "verdict": "..."
}
```

## Последствия

- bitnami/kafka в Docker Compose (KRaft mode, без ZooKeeper)
- aiokafka producer в backend
- Consumer не реализован в MVP — читать можно через kafka-console-consumer для демонстрации
