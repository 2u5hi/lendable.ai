import boto3
import uuid
from fastapi import UploadFile
from app.config import settings


def get_s3_client():
    return boto3.client(
        "s3",
        region_name=settings.aws_region,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
    )


async def upload_document(file: UploadFile, max_bytes: int | None = None) -> tuple[str, str]:
    """Upload file to S3, return (document_id, s3_key)."""
    s3 = get_s3_client()
    document_id = str(uuid.uuid4())
    # Restrict extension to known-safe values to prevent path/content-type confusion
    raw_ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else "pdf"
    extension = raw_ext if raw_ext in {"pdf", "jpg", "jpeg", "png", "tiff", "tif"} else "pdf"
    s3_key = f"documents/{document_id}.{extension}"

    contents = await file.read()
    if max_bytes and len(contents) > max_bytes:
        raise ValueError(f"File exceeds {max_bytes // 1024 // 1024} MB limit.")

    s3.put_object(
        Bucket=settings.s3_bucket_name,
        Key=s3_key,
        Body=contents,
        ContentType=file.content_type or "application/pdf",
        ServerSideEncryption="AES256",
    )

    return document_id, s3_key


def get_presigned_url(s3_key: str, expires_in: int = 3600) -> str:
    s3 = get_s3_client()
    return s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.s3_bucket_name, "Key": s3_key},
        ExpiresIn=expires_in,
    )


def delete_document(s3_key: str):
    s3 = get_s3_client()
    s3.delete_object(Bucket=settings.s3_bucket_name, Key=s3_key)
