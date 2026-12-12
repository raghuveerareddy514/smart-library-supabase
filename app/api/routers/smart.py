"""Recommendations + analytics/reports router (via store — works on both backends)."""
from collections import Counter
from fastapi import APIRouter, Depends

from app.db.database import get_db
from app.db import store
from app.schemas.schemas import BookOut
from app.core.deps import get_current_user, require_role
from app.ml.recommender import recommend_books

router = APIRouter(prefix="/smart", tags=["smart"])


@router.get("/recommendations", response_model=list[BookOut])
def my_recommendations(db=Depends(get_db), user=Depends(get_current_user)):
    """Personalized book recommendations for the logged-in student."""
    ids = recommend_books(user.id, db)
    if not ids:
        # cold-start: just return top-rated books
        books = sorted(store.fetch_all(db, "books"),
                       key=lambda b: b.avg_rating or 0, reverse=True)[:5]
        return books
    # preserve order
    books = store.fetch_all(db, "books")
    books_by_id = {b.id: b for b in books}
    return [books_by_id[i] for i in ids if i in books_by_id]


@router.get("/reports/overview")
def report_overview(db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    books = store.fetch_all(db, "books")
    issues = store.fetch_all(db, "issues")
    users = store.fetch_all(db, "users")
    fines = store.fetch_all(db, "fines")

    total_copies = sum(b.total_copies or 0 for b in books)
    available = sum(b.available_copies or 0 for b in books)
    active_issues = [i for i in issues if i.status == "active"]
    from datetime import datetime, timezone
    today = datetime.now(timezone.utc).date()
    overdue = [i for i in active_issues if i.due_date < today]
    unpaid = [f for f in fines if f.status == "unpaid"]
    students = [u for u in users if u.role == "student"]
    return {
        "total_book_copies": total_copies,
        "available_copies": available,
        "active_issues": len(active_issues),
        "overdue_issues": len(overdue),
        "unpaid_fines_total": round(sum(f.amount for f in unpaid), 2),
        "students": len(students),
    }


@router.get("/reports/popular-books")
def report_popular(limit: int = 10, db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    issues = store.fetch_all(db, "issues")
    counts = Counter(i.book_id for i in issues)
    books_by_id = {b.id: b for b in store.fetch_all(db, "books")}
    result = []
    for book_id, cnt in counts.most_common(limit):
        b = books_by_id.get(book_id)
        if b:
            result.append({"book_id": b.id, "title": b.title,
                           "borrows": cnt, "avg_rating": b.avg_rating})
    return result


@router.get("/reports/top-fines")
def report_top_fines(limit: int = 10, db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    fines = [f for f in store.fetch_all(db, "fines") if f.status == "unpaid"]
    totals = Counter()
    for f in fines:
        totals[f.student_id] += f.amount
    users_by_id = {u.id: u for u in store.fetch_all(db, "users")}
    result = []
    for sid, total in totals.most_common(limit):
        u = users_by_id.get(sid)
        if u:
            result.append({"student_id": sid, "name": u.full_name,
                           "roll_no": u.roll_no, "total_due": round(float(total), 2)})
    return result


@router.get("/reports/category-distribution")
def report_category_distribution(db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    books = store.fetch_all(db, "books")
    counts = Counter()
    for b in books:
        for bc in b.categories:
            counts[bc.category.name] += 1
    return [{"category": name, "books": cnt} for name, cnt in counts.items()]
