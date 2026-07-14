# ADR-002: ClickHouse для хранения eval_log

## Статус
Принято

## Контекст

Каждая оценка генерирует запись с JSON scores, remarks, CoT-текстом.
При масштабировании до 10k+ оценок нужен аналитический движок для:
- агрегации по критериям (средний score по типам документов)
- temporal аналитики (динамика качества за период)
- поиска по вердиктам и критериям

## Решение

ClickHouse вместо PostgreSQL для eval_log. Причины:
- **Columnar storage**: аналитические запросы (AVG score по criterion) в 10-100x быстрее
- **Compression**: JSON-поля (remarks, CoT) хорошо жмутся
- **Stack alignment**: ClickHouse — основной аналитический движок в Ozon Tech
- **MergeTree**: партиционирование по дате из коробки

PostgreSQL остаётся для pgvector (legal_chunks) — OLTP нагрузка.

## Последствия

- Дополнительный сервис в Docker Compose
- clickhouse-connect клиент (синхронный, достаточно для write path)
- Schema ClickHouse отличается от Postgres (нет NULL, другие типы)
