from datetime import timedelta
from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    import hashlib
    from temporal.activities import (
        ParseInput,
        EvalInput,
        CaseInput,
        parse_document_activity,
        upload_document_activity,
        judge_document_activity,
        judge_dialogue_activity,
        judge_case_activity,
        log_and_publish_activity,
    )

RETRY = RetryPolicy(maximum_attempts=3, initial_interval=timedelta(seconds=2))
TIMEOUT = timedelta(minutes=5)


@workflow.defn
class DocumentEvaluationWorkflow:
    @workflow.run
    async def run(self, task_id: str, filename: str, content: bytes | None, text: str | None) -> dict:
        # 1. Parse
        parsed_text, doc_hash = await workflow.execute_activity(
            parse_document_activity,
            ParseInput(content=content, text=text, filename=filename),
            start_to_close_timeout=TIMEOUT,
            retry_policy=RETRY,
        )

        # 2. Upload to MinIO (non-blocking, best-effort)
        if content:
            await workflow.execute_activity(
                upload_document_activity,
                args=[doc_hash, filename, content],
                start_to_close_timeout=TIMEOUT,
                retry_policy=RETRY,
            )

        # 3. Judge
        eval_inp = EvalInput(
            task_id=task_id,
            doc_hash=doc_hash,
            doc_name=filename,
            text=parsed_text,
            eval_type="document",
        )
        result = await workflow.execute_activity(
            judge_document_activity,
            eval_inp,
            start_to_close_timeout=timedelta(minutes=3),
            retry_policy=RETRY,
        )

        # 4. Log + Kafka
        await workflow.execute_activity(
            log_and_publish_activity,
            args=[task_id, "document", eval_inp, result],
            start_to_close_timeout=TIMEOUT,
            retry_policy=RETRY,
        )

        return result


@workflow.defn
class CaseEvaluationWorkflow:
    @workflow.run
    async def run(self, task_id: str, documents: list[dict]) -> dict:
        case_hash = hashlib.sha256(
            str([d["filename"] for d in documents]).encode()
        ).hexdigest()[:16]

        case_inp = CaseInput(task_id=task_id, documents=documents)
        result = await workflow.execute_activity(
            judge_case_activity,
            case_inp,
            start_to_close_timeout=timedelta(minutes=5),
            retry_policy=RETRY,
        )

        eval_inp = EvalInput(
            task_id=task_id,
            doc_hash=case_hash,
            doc_name=f"case:{len(documents)}docs",
            text="",
            eval_type="case",
        )
        await workflow.execute_activity(
            log_and_publish_activity,
            args=[task_id, "case", eval_inp, result],
            start_to_close_timeout=TIMEOUT,
            retry_policy=RETRY,
        )

        return result


@workflow.defn
class DialogueEvaluationWorkflow:
    @workflow.run
    async def run(self, task_id: str, turns: list[dict], dialogue_id: str) -> dict:
        eval_inp = EvalInput(
            task_id=task_id,
            doc_hash=dialogue_id,
            doc_name=f"dialogue:{dialogue_id}",
            text="",
            eval_type="dialogue",
            turns=turns,
        )

        result = await workflow.execute_activity(
            judge_dialogue_activity,
            eval_inp,
            start_to_close_timeout=timedelta(minutes=3),
            retry_policy=RETRY,
        )

        await workflow.execute_activity(
            log_and_publish_activity,
            args=[task_id, "dialogue", eval_inp, result],
            start_to_close_timeout=TIMEOUT,
            retry_policy=RETRY,
        )

        return result
