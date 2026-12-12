"""Issues + returns router, including QR-scan issue/return (via store)."""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status

from app.db.database import get_db
from app.db import store
from app.schemas.schemas import IssueCreate, IssueOut, ReturnOut, QRSendPayload, Msg
from app.core.deps import get_current_user, require_role
from app.core.config import settings
from app.services.fines import compute_due_date, compute_fine
from app.services.notifications import notify

router = APIRouter(prefix="/issues", tags=["issues"])


def _utcnow():
    return datetime.now(timezone.utc)


# --------------------------------------------------------------------------- #
#  Issue
# --------------------------------------------------------------------------- #
@router.post("", response_model=IssueOut, status_code=status.HTTP_201_CREATED)
def issue_book(payload: IssueCreate, db=Depends(get_db), user=Depends(get_current_user)):
    if user.role != "student":
        raise HTTPException(status_code=403, detail="Only students can borrow books")
    book = store.get(db, "books", payload.book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    if book.available_copies <= 0:
        raise HTTPException(status_code=400, detail="No copies available — please reserve instead")

    active_count = len([i for i in store.find(db, "issues", student_id=user.id)
                        if i.status == "active"])
    if active_count >= settings.MAX_BOOKS_PER_STUDENT:
        raise HTTPException(status_code=400, detail=f"Max {settings.MAX_BOOKS_PER_STUDENT} books allowed")

    # pick a copy
    if payload.copy_id:
        copy = store.get(db, "book_copies", payload.copy_id)
        if not copy or copy.book_id != book.id:
            raise HTTPException(status_code=400, detail="No physical copy available")
    else:
        copy = store.find_one(db, "book_copies", book_id=book.id, status="available")
    if not copy:
        raise HTTPException(status_code=400, detail="No physical copy available")
    if copy.status != "available":
        raise HTTPException(status_code=400, detail="Copy is not available")

    now = _utcnow()
    issue = store.insert(db, "issues", {
        "student_id": user.id,
        "book_id": book.id,
        "copy_id": copy.id,
        "issued_at": now,
        "due_date": compute_due_date(now),
        "returned_at": None,
        "status": "active",
    })
    store.update(db, "book_copies", copy.id, {"status": "issued"})
    store.update(db, "books", book.id, {
        "available_copies": max(0, book.available_copies - 1),
        "updated_at": now,
    })

    notify(db, user.id, "Book Issued",
           f"You borrowed '{book.title}'. Due date: {issue.due_date.isoformat()}.",
           type="info")
    return issue


@router.post("/scan", response_model=IssueOut)
def scan_action(payload: QRSendPayload, db=Depends(get_db), user=Depends(get_current_user)):
    """Issue or return a book by scanning its QR code."""
    copy = store.find_one(db, "book_copies", qr_token=payload.qr_token)
    if not copy:
        raise HTTPException(status_code=404, detail="QR code did not match any book copy")
    book = store.get(db, "books", copy.book_id)

    if payload.action == "issue":
        if copy.status != "available":
            raise HTTPException(status_code=400, detail="Copy not available")
        if user.role != "student":
            raise HTTPException(status_code=403, detail="Only students can borrow")
        active_count = len([i for i in store.find(db, "issues", student_id=user.id)
                            if i.status == "active"])
        if active_count >= settings.MAX_BOOKS_PER_STUDENT:
            raise HTTPException(status_code=400, detail="Borrowing limit reached")
        now = _utcnow()
        issue = store.insert(db, "issues", {
            "student_id": user.id, "book_id": book.id, "copy_id": copy.id,
            "issued_at": now, "due_date": compute_due_date(now),
            "returned_at": None, "status": "active",
        })
        store.update(db, "book_copies", copy.id, {"status": "issued"})
        store.update(db, "books", book.id, {
            "available_copies": max(0, book.available_copies - 1),
            "updated_at": now,
        })
        notify(db, user.id, "Book Issued (QR)",
               f"'{book.title}' issued via QR. Due {issue.due_date}.", type="info")
        return issue

    elif payload.action == "return":
        active = [i for i in store.find(db, "issues", copy_id=copy.id)
                  if i.status == "active"]
        if not active:
            raise HTTPException(status_code=400, detail="No active issue for this copy")
        issue = max(active, key=lambda i: i.issued_at)
        if issue.student_id != user.id and user.role not in ("librarian", "admin"):
            raise HTTPException(status_code=403, detail="You did not borrow this book")
        _perform_return(db, issue, book, copy)
        return store.get(db, "issues", issue.id)
    raise HTTPException(status_code=400, detail="Invalid action")


# --------------------------------------------------------------------------- #
#  Return
# --------------------------------------------------------------------------- #
@router.post("/{issue_id}/return", response_model=ReturnOut)
def return_book(issue_id: int, db=Depends(get_db), user=Depends(get_current_user)):
    issue = store.get(db, "issues", issue_id)
    if not issue:
        raise HTTPException(status_code=404, detail="Issue record not found")
    if issue.status == "returned":
        raise HTTPException(status_code=400, detail="Already returned")
    if issue.student_id != user.id and user.role not in ("librarian", "admin"):
        raise HTTPException(status_code=403, detail="Not allowed")
    book = store.get(db, "books", issue.book_id)
    copy = store.get(db, "book_copies", issue.copy_id)
    return _perform_return(db, issue, book, copy)


def _perform_return(db, issue, book, copy=None) -> ReturnOut:
    now = _utcnow()
    today = now.date()
    days_late, fine_amount = compute_fine(today, issue.due_date)

    store.update(db, "issues", issue.id, {"returned_at": now, "status": "returned"})
    if copy:
        store.update(db, "book_copies", copy.id, {"status": "available"})
    store.update(db, "books", book.id, {
        "available_copies": min(book.total_copies, book.available_copies + 1),
        "updated_at": now,
    })

    log = store.insert(db, "returns", {
        "issue_id": issue.id, "returned_at": now, "days_late": days_late,
    })

    if fine_amount > 0:
        store.insert(db, "fines", {
            "student_id": issue.student_id, "issue_id": issue.id,
            "amount": fine_amount, "days_late": days_late,
            "status": "unpaid", "paid_at": None, "created_at": now,
        })
        notify(db, issue.student_id, "Fine Applied",
               f"₹{fine_amount} fine for '{book.title}' ({days_late} days late).",
               type="fine")
    else:
        notify(db, issue.student_id, "Book Returned",
               f"'{book.title}' returned on time. Thank you!", type="info")

    return log


# --------------------------------------------------------------------------- #
#  List issues
# --------------------------------------------------------------------------- #
@router.get("", response_model=list[IssueOut])
def list_my_issues(db=Depends(get_db), user=Depends(get_current_user)):
    issues = store.fetch_all(db, "issues")
    if user.role == "student":
        issues = [i for i in issues if i.student_id == user.id]
    issues.sort(key=lambda i: i.issued_at, reverse=True)
    return issues[:100]


@router.get("/student/{student_id}", response_model=list[IssueOut])
def list_student_issues(student_id: int, db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    issues = store.find(db, "issues", student_id=student_id)
    issues.sort(key=lambda i: i.issued_at, reverse=True)
    return issues


@router.get("/overdue", response_model=list[IssueOut])
def list_overdue(db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    today = _utcnow().date()
    return [i for i in store.fetch_all(db, "issues")
            if i.status == "active" and i.due_date < today]
