"""Reservations router (via store)."""
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status

from app.db.database import get_db
from app.db import store
from app.schemas.schemas import ReservationCreate, ReservationOut, Msg
from app.core.deps import get_current_user, require_role
from app.services.notifications import notify

router = APIRouter(prefix="/reservations", tags=["reservations"])

RESERVATION_HOLD_HOURS = 48


@router.post("", response_model=ReservationOut, status_code=status.HTTP_201_CREATED)
def reserve_book(payload: ReservationCreate, db=Depends(get_db), user=Depends(get_current_user)):
    if user.role != "student":
        raise HTTPException(status_code=403, detail="Only students can reserve")
    book = store.get(db, "books", payload.book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    if book.available_copies > 0:
        raise HTTPException(status_code=400, detail="Book is available — issue it directly instead")
    existing = [r for r in store.find(db, "reservations", student_id=user.id, book_id=book.id)
                if r.status in ("pending", "approved")]
    if existing:
        raise HTTPException(status_code=400, detail="Already reserved")

    now = store.utcnow()
    res = store.insert(db, "reservations", {
        "student_id": user.id, "book_id": book.id,
        "reserved_at": now, "expires_at": now + timedelta(hours=RESERVATION_HOLD_HOURS),
        "status": "pending",
    })
    notify(db, user.id, "Reservation Placed",
           f"You reserved '{book.title}'. You'll be notified when it's available.",
           type="reservation")
    return res


@router.get("", response_model=list[ReservationOut])
def list_my_reservations(db=Depends(get_db), user=Depends(get_current_user)):
    res = store.fetch_all(db, "reservations")
    if user.role == "student":
        res = [r for r in res if r.student_id == user.id]
    res.sort(key=lambda r: r.reserved_at, reverse=True)
    return res[:100]


@router.patch("/{reservation_id}/approve", response_model=ReservationOut)
def approve_reservation(reservation_id: int, db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    res = store.get(db, "reservations", reservation_id)
    if not res:
        raise HTTPException(status_code=404, detail="Reservation not found")
    if res.status != "pending":
        raise HTTPException(status_code=400, detail=f"Cannot approve reservation in '{res.status}' state")
    book = store.get(db, "books", res.book_id)
    if book.available_copies <= 0:
        raise HTTPException(status_code=400, detail="Still no copies available")
    updated = store.update(db, "reservations", reservation_id, {"status": "approved"})
    notify(db, res.student_id, "Reservation Approved",
           f"Your reservation for '{book.title}' is approved. Please collect it within {RESERVATION_HOLD_HOURS}h.",
           type="reservation")
    return updated


@router.delete("/{reservation_id}", response_model=Msg)
def cancel_reservation(reservation_id: int, db=Depends(get_db), user=Depends(get_current_user)):
    res = store.get(db, "reservations", reservation_id)
    if not res:
        raise HTTPException(status_code=404, detail="Reservation not found")
    if res.student_id != user.id and user.role not in ("librarian", "admin"):
        raise HTTPException(status_code=403, detail="Not allowed")
    store.update(db, "reservations", reservation_id, {"status": "cancelled"})
    return Msg(message="Reservation cancelled")
