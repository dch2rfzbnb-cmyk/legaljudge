from fastapi import APIRouter, HTTPException
from temporalio.client import Client, WorkflowExecutionStatus
from temporalio.service import RPCError

from config import get_settings
from services.cache import Cache

router = APIRouter()


async def _get_temporal_client() -> Client:
    settings = get_settings()
    return await Client.connect(settings.temporal_host, namespace=settings.temporal_namespace)


@router.get("/{task_id}")
async def get_result(task_id: str):
    # Fast path: check cache first
    cached = await Cache.get_result(task_id)
    if cached:
        return {"task_id": task_id, "status": "completed", "result": cached}

    # Fallback: query Temporal workflow state
    try:
        client = await _get_temporal_client()
        handle = client.get_workflow_handle(task_id)
        desc = await handle.describe()
        status = desc.status

        if status == WorkflowExecutionStatus.RUNNING:
            return {"task_id": task_id, "status": "processing"}
        if status in (
            WorkflowExecutionStatus.FAILED,
            WorkflowExecutionStatus.TERMINATED,
            WorkflowExecutionStatus.TIMED_OUT,
            WorkflowExecutionStatus.CANCELED,
        ):
            return {"task_id": task_id, "status": "failed"}
        if status == WorkflowExecutionStatus.COMPLETED:
            result = await handle.result()
            await Cache.set_result(task_id, result)
            return {"task_id": task_id, "status": "completed", "result": result}

        return {"task_id": task_id, "status": str(status)}

    except RPCError:
        raise HTTPException(status_code=404, detail="Task not found")
