import json
from fastapi import APIRouter, Query

from db.clickhouse import get_clickhouse

router = APIRouter()

ALLOWED_TYPES = {"document", "dialogue", "case"}


@router.get("")
async def get_history(
    limit: int = Query(default=50, ge=1, le=500),
    eval_type: str | None = Query(default=None),
):
    """Return recent evaluations from ClickHouse."""
    client = get_clickhouse()

    where = ""
    params: dict = {"limit": limit}
    if eval_type and eval_type in ALLOWED_TYPES:
        where = "WHERE eval_type = {eval_type:String}"
        params["eval_type"] = eval_type

    result = client.query(
        f"""
        SELECT
            toString(id)  AS id,
            doc_name,
            eval_type,
            total_score,
            verdict,
            scores,
            formatDateTime(created_at, '%Y-%m-%d %H:%i') AS created_at
        FROM eval_log
        {where}
        ORDER BY created_at DESC
        LIMIT {{limit:UInt32}}
        """,
        parameters=params,
    )

    rows = []
    for row in result.named_results():
        rows.append({
            "id": row["id"],
            "doc_name": row["doc_name"],
            "eval_type": row["eval_type"],
            "total_score": round(float(row["total_score"]), 1),
            "verdict": row["verdict"],
            "scores": json.loads(row["scores"]) if row["scores"] else {},
            "created_at": row["created_at"],
        })

    return {"items": rows, "total": len(rows)}
