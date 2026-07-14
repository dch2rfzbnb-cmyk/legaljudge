import logging
import io
import aioboto3
from botocore.exceptions import ClientError
from config import get_settings

logger = logging.getLogger(__name__)


def _session():
    settings = get_settings()
    return aioboto3.Session(
        aws_access_key_id=settings.minio_root_user,
        aws_secret_access_key=settings.minio_root_password,
    )


async def upload_document(doc_hash: str, filename: str, data: bytes) -> str:
    """Upload document to MinIO. Returns object key."""
    settings = get_settings()
    key = f"{doc_hash}/{filename}"
    async with _session().client(
        "s3",
        endpoint_url=f"http://{settings.minio_endpoint}",
    ) as s3:
        try:
            await s3.create_bucket(Bucket=settings.minio_bucket_documents)
        except ClientError:
            pass  # bucket already exists
        await s3.put_object(
            Bucket=settings.minio_bucket_documents,
            Key=key,
            Body=data,
        )
    logger.info("Uploaded %s to MinIO: %s", filename, key)
    return key


async def download_document(key: str) -> bytes:
    settings = get_settings()
    async with _session().client(
        "s3",
        endpoint_url=f"http://{settings.minio_endpoint}",
    ) as s3:
        response = await s3.get_object(
            Bucket=settings.minio_bucket_documents,
            Key=key,
        )
        return await response["Body"].read()
