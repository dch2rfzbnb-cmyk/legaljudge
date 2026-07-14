import asyncio
import logging

from temporalio.client import Client
from temporalio.worker import Worker

from config import get_settings
from temporal.workflows import DocumentEvaluationWorkflow, DialogueEvaluationWorkflow, CaseEvaluationWorkflow
from temporal.activities import (
    parse_document_activity,
    upload_document_activity,
    embed_and_retrieve_activity,
    judge_document_activity,
    judge_dialogue_activity,
    judge_case_activity,
    log_and_publish_activity,
)
from db.postgres import init_pool
from db.clickhouse import init_clickhouse
from services.cache import Cache
from services.embedder import Embedder
from kafka.producer import start_producer

logger = logging.getLogger(__name__)


async def main():
    settings = get_settings()
    logging.basicConfig(level=settings.log_level)

    await init_pool()
    await init_clickhouse()
    await Cache.connect()
    await start_producer()
    Embedder.get_instance()

    client = await Client.connect(settings.temporal_host, namespace=settings.temporal_namespace)

    worker = Worker(
        client,
        task_queue="legaljudge-queue",
        workflows=[DocumentEvaluationWorkflow, DialogueEvaluationWorkflow, CaseEvaluationWorkflow],
        activities=[
            parse_document_activity,
            upload_document_activity,
            embed_and_retrieve_activity,
            judge_document_activity,
            judge_dialogue_activity,
            judge_case_activity,
            log_and_publish_activity,
        ],
    )
    logger.info("Temporal worker started on queue: legaljudge-queue")
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
