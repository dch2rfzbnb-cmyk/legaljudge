import json
import logging
from aiokafka import AIOKafkaProducer
from config import get_settings

logger = logging.getLogger(__name__)

_producer: AIOKafkaProducer | None = None


async def start_producer() -> None:
    global _producer
    settings = get_settings()
    _producer = AIOKafkaProducer(
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_serializer=lambda v: json.dumps(v).encode(),
    )
    await _producer.start()
    logger.info("Kafka producer started")


async def stop_producer() -> None:
    if _producer:
        await _producer.stop()


async def publish_eval_completed(
    task_id: str,
    eval_type: str,
    doc_hash: str,
    total_score: float,
    verdict: str,
) -> None:
    if _producer is None:
        logger.warning("Kafka producer not started, skipping publish")
        return

    settings = get_settings()
    event = {
        "task_id": task_id,
        "eval_type": eval_type,
        "doc_hash": doc_hash,
        "total_score": total_score,
        "verdict": verdict,
    }
    await _producer.send_and_wait(settings.kafka_topic_eval_completed, event)
    logger.info("Published eval_completed event: task_id=%s", task_id)
