import clickhouse_connect
from clickhouse_connect.driver.client import Client
from config import get_settings

_client: Client | None = None


async def init_clickhouse() -> None:
    global _client
    settings = get_settings()
    _client = clickhouse_connect.get_client(
        host=settings.clickhouse_host,
        port=settings.clickhouse_port,
        database=settings.clickhouse_db,
        username=settings.clickhouse_user,
        password=settings.clickhouse_password,
    )
    _client.command("""
        CREATE TABLE IF NOT EXISTS eval_log (
            id           UUID DEFAULT generateUUIDv4(),
            doc_hash     String,
            doc_name     String,
            eval_type    LowCardinality(String),
            scores       String,
            remarks      String,
            cot          String,
            verdict      String,
            total_score  Float32,
            model_used   String,
            created_at   DateTime DEFAULT now()
        ) ENGINE = MergeTree()
        ORDER BY (created_at, eval_type)
    """)
    # Migrate existing tables from Enum8 to LowCardinality(String)
    try:
        _client.command(
            "ALTER TABLE eval_log MODIFY COLUMN eval_type LowCardinality(String)"
        )
    except Exception:
        pass


def get_clickhouse() -> Client:
    if _client is None:
        raise RuntimeError("ClickHouse client not initialized")
    return _client


def log_evaluation(
    doc_hash: str,
    doc_name: str,
    eval_type: str,
    scores: str,
    remarks: str,
    cot: str,
    verdict: str,
    total_score: float,
    model_used: str,
) -> None:
    client = get_clickhouse()
    client.insert(
        "eval_log",
        [[doc_hash, doc_name, eval_type, scores, remarks, cot, verdict, total_score, model_used]],
        column_names=["doc_hash", "doc_name", "eval_type", "scores", "remarks", "cot", "verdict", "total_score", "model_used"],
    )
