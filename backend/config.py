from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # Anthropic
    anthropic_api_key: str

    # PostgreSQL
    postgres_user: str = "legaljudge"
    postgres_password: str = "changeme"
    postgres_db: str = "legaljudge"
    postgres_host: str = "postgres"
    postgres_port: int = 5432

    @property
    def postgres_dsn(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # ClickHouse
    clickhouse_host: str = "clickhouse"
    clickhouse_port: int = 8123
    clickhouse_db: str = "legaljudge"
    clickhouse_user: str = "legaljudge"
    clickhouse_password: str = "changeme"

    # Redis
    redis_url: str = "redis://redis:6379/0"

    # Temporal
    temporal_host: str = "temporal:7233"
    temporal_namespace: str = "default"

    # MinIO
    minio_endpoint: str = "minio:9000"
    minio_root_user: str = "minioadmin"
    minio_root_password: str = "minioadmin"
    minio_bucket_documents: str = "documents"
    minio_bucket_raw: str = "raw-data"

    # Kafka
    kafka_bootstrap_servers: str = "kafka:9092"
    kafka_topic_eval_completed: str = "eval.completed"

    # Embedder
    embedding_model: str = "cointegrated/rubert-tiny2"
    embedding_dim: int = 312

    # App
    max_doc_size_mb: int = 10
    top_k_retrieval: int = 5
    cache_ttl_seconds: int = 3600
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
