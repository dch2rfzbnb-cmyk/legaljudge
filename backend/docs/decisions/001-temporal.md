# ADR-001: Temporal для оркестрации pipeline оценки

## Статус
Принято

## Контекст

Pipeline оценки документа состоит из 5+ шагов (parse → upload → retrieve → judge → log → kafka).
Каждый шаг может упасть независимо. Нужна гарантия доставки и возможность retry без потери состояния.

## Рассматриваемые варианты

1. **Temporal** — workflow orchestration с persist state, retry semantics, visibility UI
2. **Celery + Redis** — проще в setup, но нет встроенного state persistence; при restart — потеря workflow
3. **FastAPI Background Tasks** — годится для простых задач, не для многошаговых pipeline с retry

## Решение

Temporal. Причины:
- **Durability**: состояние workflow сохраняется в Postgres — перезапуск воркера не теряет прогресс
- **Retry policy**: каждый activity настраивается отдельно (максимум попыток, backoff)
- **Visibility**: Temporal UI из коробки — можно видеть статус каждого workflow в реальном времени
- **Saga pattern**: если judge упал — можно не повторять parse (дорогую операцию)
- **Portfolio value**: Temporal используется в production в Uber, Stripe, Netflix

## Последствия

- Дополнительный сервис в Docker Compose (+~200MB RAM)
- Temporal Worker — отдельный процесс
- Кривая обучения для Python SDK (первые 2-3 часа)
