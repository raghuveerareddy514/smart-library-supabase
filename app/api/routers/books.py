"""Books router: CRUD + smart semantic search + authors/categories + reviews (via store)."""
import os
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse

from app.db.database import get_db
from app.db import store
from app.schemas.schemas import (
    BookCreate, BookUpdate, BookOut, AuthorCreate, AuthorOut,
    CategoryCreate, CategoryOut, BookCopyOut, ReviewCreate, ReviewOut, Msg,
)
from app.core.deps import get_current_user, require_role
from app.core.config import settings
from app.services.qr_service import generate_qr_token, generate_qr_image

router = APIRouter(prefix="/books", tags=["books"])


def _book_text(b) -> str:
    """Everything searchable about a book in one text blob."""
    authors = " ".join(ba.author.name for ba in b.authors)
    cats = " ".join(bc.category.name for bc in b.categories)
    return f"{b.title} {b.tags or ''} {b.description or ''} {authors} {cats}".lower().strip()


# --------------------------------------------------------------------------- #
#  Authors & Categories
# --------------------------------------------------------------------------- #
@router.post("/authors", response_model=AuthorOut, status_code=201)
def create_author(payload: AuthorCreate, db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    if store.find_one(db, "authors", name=payload.name):
        raise HTTPException(status_code=400, detail="Author already exists")
    return store.insert(db, "authors", {"name": payload.name, "bio": payload.bio})


@router.get("/authors", response_model=list[AuthorOut])
def list_authors(db=Depends(get_db)):
    authors = store.fetch_all(db, "authors")
    authors.sort(key=lambda a: a.name)
    return authors


@router.post("/categories", response_model=CategoryOut, status_code=201)
def create_category(payload: CategoryCreate, db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    if store.find_one(db, "categories", name=payload.name):
        raise HTTPException(status_code=400, detail="Category already exists")
    return store.insert(db, "categories", {"name": payload.name, "description": payload.description})


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db=Depends(get_db)):
    cats = store.fetch_all(db, "categories")
    cats.sort(key=lambda c: c.name)
    return cats


# --------------------------------------------------------------------------- #
#  Book CRUD
# --------------------------------------------------------------------------- #
@router.post("", response_model=BookOut, status_code=status.HTTP_201_CREATED)
def create_book(payload: BookCreate, db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    now = store.utcnow()
    book = store.insert(db, "books", {
        "isbn": payload.isbn,
        "title": payload.title,
        "publisher": payload.publisher,
        "edition": payload.edition,
        "description": payload.description,
        "tags": payload.tags,
        "digital_file_key": payload.digital_file_key,
        "location_rack": payload.location_rack,
        "cover_image": payload.cover_image,
        "total_copies": payload.total_copies,
        "available_copies": payload.total_copies,
        "avg_rating": 0.0,
        "created_at": now,
        "updated_at": now,
    })

    store.set_book_links(db, book.id, payload.author_ids, payload.category_ids)

    # generate physical copies + QR codes
    for i in range(1, payload.total_copies + 1):
        copy_code = f"LIB-{book.id:04d}-{i:02d}"
        token = generate_qr_token()
        generate_qr_image(token, copy_code)
        store.insert(db, "book_copies", {
            "book_id": book.id, "copy_code": copy_code,
            "qr_token": token, "status": "available",
        })

    return store.get(db, "books", book.id)


@router.get("", response_model=list[BookOut])
def list_books(
    q: str | None = Query(None, description="Title / author / tag keyword"),
    category: str | None = None,
    limit: int = Query(50, le=200),
    db=Depends(get_db),
):
    books = store.fetch_all(db, "books")
    if q:
        ql = q.lower()
        books = [b for b in books
                 if ql in (b.title or "").lower()
                 or ql in (b.tags or "").lower()
                 or ql in (b.description or "").lower()]
    if category:
        books = [b for b in books
                 if any(bc.category.name.lower() == category.lower() for bc in b.categories)]
    books.sort(key=lambda b: (b.title or "").lower())
    return books[:limit]


@router.get("/smart-search")
def smart_search(
    q: str = Query(..., description="Natural-language query e.g. 'books related to artificial intelligence'"),
    limit: int = Query(15, le=50),
    db=Depends(get_db),
):
    """Smart search: TF-IDF ranking over title+tags+description+authors.

    Ranks books by semantic similarity to the free-text query rather than
    requiring an exact title match.
    """
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    books = store.fetch_all(db, "books")[:500]
    if not books:
        return []

    corpus = [_book_text(b) for b in books]
    try:
        tfidf = TfidfVectorizer(stop_words="english")
        matrix = tfidf.fit_transform(corpus)
        qvec = tfidf.transform([q.lower()])
        sims = cosine_similarity(qvec, matrix).flatten()
    except ValueError:
        sims = np.zeros(len(books))
    ranked_idx = sims.argsort()[::-1][:limit]
    results = []
    for i in ranked_idx:
        if sims[i] <= 0:
            continue
        b = books[i]
        results.append({
            "id": b.id, "title": b.title, "score": round(float(sims[i]), 4),
            "tags": b.tags, "available_copies": b.available_copies,
            "authors": [ba.author.name for ba in b.authors],
        })
    return results


@router.get("/{book_id}", response_model=BookOut)
def get_book(book_id: int, db=Depends(get_db)):
    book = store.get(db, "books", book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@router.patch("/{book_id}", response_model=BookOut)
def update_book(book_id: int, payload: BookUpdate, db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    book = store.get(db, "books", book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    data = payload.model_dump(exclude_unset=True)
    author_ids = data.pop("author_ids", None)
    category_ids = data.pop("category_ids", None)

    if data:
        data["updated_at"] = store.utcnow()
        store.update(db, "books", book_id, data)
    if author_ids is not None or category_ids is not None:
        store.set_book_links(db, book_id,
                            author_ids if author_ids is not None else [ba.author.id for ba in book.authors],
                            category_ids if category_ids is not None else [bc.category.id for bc in book.categories])

    return store.get(db, "books", book_id)


@router.delete("/{book_id}", response_model=Msg)
def delete_book(book_id: int, db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    book = store.get(db, "books", book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    store.delete_book_cascade(db, book_id)
    return Msg(message="Book deleted")


# --------------------------------------------------------------------------- #
#  Copies + QR
# --------------------------------------------------------------------------- #
@router.get("/{book_id}/copies", response_model=list[BookCopyOut])
def list_copies(book_id: int, db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    copies = store.find(db, "book_copies", book_id=book_id)
    copies.sort(key=lambda c: c.id)
    return copies


@router.get("/{book_id}/copies/{copy_id}/qr")
def get_qr_image(book_id: int, copy_id: int, db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    copy = store.get(db, "book_copies", copy_id)
    if not copy or copy.book_id != book_id:
        raise HTTPException(status_code=404, detail="Copy not found")
    path = os.path.join(settings.QR_DIR, f"{copy.copy_code}.png")
    if not os.path.exists(path):
        generate_qr_image(copy.qr_token, copy.copy_code)
    return FileResponse(path, media_type="image/png")


# --------------------------------------------------------------------------- #
#  Reviews
# --------------------------------------------------------------------------- #
@router.post("/{book_id}/reviews", response_model=ReviewOut, status_code=201)
def add_review(book_id: int, payload: ReviewCreate, db=Depends(get_db), user=Depends(get_current_user)):
    book = store.get(db, "books", book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    existing = store.find_one(db, "reviews", book_id=book_id, student_id=user.id)
    if existing:
        raise HTTPException(status_code=400, detail="You already reviewed this book")
    review = store.insert(db, "reviews", {
        "book_id": book_id, "student_id": user.id,
        "rating": payload.rating, "comment": payload.comment,
        "created_at": store.utcnow(),
    })
    # recompute avg rating
    reviews = store.find(db, "reviews", book_id=book_id)
    store.update(db, "books", book_id, {
        "avg_rating": round(sum(r.rating for r in reviews) / len(reviews), 2),
        "updated_at": store.utcnow(),
    })
    return review


@router.get("/{book_id}/reviews", response_model=list[ReviewOut])
def list_reviews(book_id: int, db=Depends(get_db)):
    reviews = store.find(db, "reviews", book_id=book_id)
    reviews.sort(key=lambda r: r.created_at, reverse=True)
    return reviews
