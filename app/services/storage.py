"""
Digital book storage service.

Uses Amazon S3 when AWS credentials and a bucket name are configured.
Falls back to local filesystem storage for development when AWS is not set up.
"""
import os
import shutil
from typing import Optional

from app.core.config import settings


def _s3_client():
    """Return a boto3 S3 client, or None if AWS is not configured."""
    if not settings.AWS_REGION or not settings.S3_BUCKET:
        return None
    try:
        import boto3
        return boto3.client("s3", region_name=settings.AWS_REGION)
    except Exception:
        return None


def is_cloud_storage() -> bool:
    """True when S3 is active, False when using local disk."""
    return _s3_client() is not None


def upload_digital_book(file_path: str, key: str) -> str:
    """
    Upload a digital book file.
    Returns the storage key (used in Book.digital_file_key).
    """
    client = _s3_client()
    if client:
        client.upload_file(file_path, settings.S3_BUCKET, key)
    else:
        os.makedirs(settings.DIGITAL_BOOKS_DIR, exist_ok=True)
        dest = os.path.join(settings.DIGITAL_BOOKS_DIR, key)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(file_path, dest)
    return key


def download_digital_book(key: str, dest_path: str) -> str:
    """Download a digital book to dest_path. Returns the local file path."""
    client = _s3_client()
    if client:
        client.download_file(settings.S3_BUCKET, key, dest_path)
    else:
        src = os.path.join(settings.DIGITAL_BOOKS_DIR, key)
        shutil.copy2(src, dest_path)
    return dest_path


def get_presigned_url(key: str, expires: int = 3600) -> Optional[str]:
    """
    Generate a presigned URL for downloading a digital book.
    Only works with S3. Returns None for local storage (use the download endpoint instead).
    """
    client = _s3_client()
    if client:
        return client.generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.S3_BUCKET, "Key": key},
            ExpiresIn=expires,
        )
    return None


def list_digital_books() -> list[dict]:
    """List all stored digital book files."""
    client = _s3_client()
    files = []
    if client:
        resp = client.list_objects_v2(Bucket=settings.S3_BUCKET)
        for obj in resp.get("Contents", []):
            files.append({
                "key": obj["Key"],
                "size": obj["Size"],
                "last_modified": str(obj["LastModified"]),
                "storage": "s3",
                "bucket": settings.S3_BUCKET,
            })
    else:
        if os.path.exists(settings.DIGITAL_BOOKS_DIR):
            for root, dirs, filenames in os.walk(settings.DIGITAL_BOOKS_DIR):
                for fname in filenames:
                    fpath = os.path.join(root, fname)
                    rel_key = os.path.relpath(fpath, settings.DIGITAL_BOOKS_DIR)
                    files.append({
                        "key": rel_key,
                        "size": os.path.getsize(fpath),
                        "last_modified": str(os.path.getmtime(fpath)),
                        "storage": "local",
                        "path": f"/static/books/{rel_key}",
                    })
    return files


def delete_digital_book(key: str) -> bool:
    """Delete a digital book file from S3 or local storage."""
    client = _s3_client()
    if client:
        client.delete_object(Bucket=settings.S3_BUCKET, Key=key)
    else:
        fpath = os.path.join(settings.DIGITAL_BOOKS_DIR, key)
        if os.path.exists(fpath):
            os.remove(fpath)
    return True
