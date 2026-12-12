"""
Digital books router — upload, download, list, and delete e-book files.

Uses S3 when AWS credentials are configured, falls back to local storage otherwise.
"""
import os
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from fastapi.responses import FileResponse, RedirectResponse

from app.db.database import get_db
from app.db import store
from app.models.models import User
from app.core.deps import get_current_user, require_role
from app.services.storage import (
    upload_digital_book, download_digital_book, get_presigned_url,
    list_digital_books, delete_digital_book, is_cloud_storage,
)
from app.schemas.schemas import Msg

router = APIRouter(prefix="/digital-books", tags=["digital-books"])


@router.get("/status")
def storage_status(_: User = Depends(get_current_user)):
    """Show whether digital book storage is using S3 or local disk."""
    return {
        "storage": "s3" if is_cloud_storage() else "local",
        "cloud_configured": is_cloud_storage(),
        "bucket": os.environ.get("S3_BUCKET", None),
        "region": os.environ.get("AWS_REGION", None),
    }


@router.get("")
def list_files(_: User = Depends(get_current_user)):
    """List all stored digital book files."""
    return list_digital_books()


@router.post("/upload/{book_id}")
async def upload_book_file(
    book_id: int,
    file: UploadFile = File(...),
    db=Depends(get_db),
    _: User = Depends(require_role("librarian", "admin")),
):
    """Upload a digital book file (PDF, EPUB, etc.) for a book."""
    book = store.get(db, "books", book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")

    ext = os.path.splitext(file.filename or "")[1] or ".pdf"
    key = f"books/{book_id}/{book.title.replace(' ', '_')}{ext}"

    # save to temp file first, then upload to S3 or local
    tmp_path = os.path.join("/tmp", f"upload_{book_id}{ext}")
    with open(tmp_path, "wb") as f:
        content = await file.read()
        f.write(content)

    upload_digital_book(tmp_path, key)
    os.remove(tmp_path)

    # update book record
    store.update(db, "books", book_id, {"digital_file_key": key, "updated_at": store.utcnow()})

    return {"message": "Digital book uploaded", "key": key, "book_id": book_id, "storage": "s3" if is_cloud_storage() else "local"}


@router.get("/download/{book_id}")
def download_book_file(book_id: int, db=Depends(get_db), user: User = Depends(get_current_user)):
    """Download a digital book. Returns a presigned S3 URL or serves the file locally."""
    book = store.get(db, "books", book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    if not book.digital_file_key:
        raise HTTPException(status_code=404, detail="No digital file for this book")

    # S3: redirect to presigned URL
    url = get_presigned_url(book.digital_file_key)
    if url:
        return {"download_url": url, "expires_in": 3600, "storage": "s3"}

    # Local: serve the file directly
    from app.core.config import settings as cfg
    local_path = os.path.join(cfg.DIGITAL_BOOKS_DIR, book.digital_file_key)
    if not os.path.exists(local_path):
        raise HTTPException(status_code=404, detail="File not found on disk")
    return FileResponse(local_path, filename=os.path.basename(book.digital_file_key))


@router.delete("/{book_id}")
def delete_book_file(book_id: int, db=Depends(get_db), _: User = Depends(require_role("librarian", "admin"))):
    """Delete the digital file associated with a book."""
    book = store.get(db, "books", book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    if not book.digital_file_key:
        raise HTTPException(status_code=400, detail="No digital file to delete")
    delete_digital_book(book.digital_file_key)
    store.update(db, "books", book_id, {"digital_file_key": None, "updated_at": store.utcnow()})
    return Msg(message="Digital file deleted")
