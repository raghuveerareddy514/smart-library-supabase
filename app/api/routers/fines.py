"""Fines router (via store)."""
from fastapi import APIRouter, Depends, HTTPException

from app.db.database import get_db
from app.db import store
from app.schemas.schemas import FineOut
from app.core.deps import get_current_user, require_role

router = APIRouter(prefix="/fines", tags=["fines"])


@router.get("", response_model=list[FineOut])
def list_fines(db=Depends(get_db), user=Depends(get_current_user)):
    fines = store.fetch_all(db, "fines")
    if user.role == "student":
        fines = [f for f in fines if f.student_id == user.id]
    fines.sort(key=lambda f: f.created_at, reverse=True)
    return fines[:100]


@router.get("/me/summary")
def my_fines_summary(db=Depends(get_db), user=Depends(get_current_user)):
    fines = store.find(db, "fines", student_id=user.id)
    unpaid = [f for f in fines if f.status == "unpaid"]
    return {
        "total_fines": len(fines),
        "unpaid_count": len(unpaid),
        "total_due": round(sum(f.amount for f in unpaid), 2),
    }


@router.post("/{fine_id}/pay", response_model=FineOut)
def pay_fine(fine_id: int, db=Depends(get_db), user=Depends(get_current_user)):
    fine = store.get(db, "fines", fine_id)
    if not fine:
        raise HTTPException(status_code=404, detail="Fine not found")
    if fine.student_id != user.id and user.role not in ("librarian", "admin"):
        raise HTTPException(status_code=403, detail="Not allowed")
    if fine.status == "paid":
        raise HTTPException(status_code=400, detail="Already paid")
    return store.update(db, "fines", fine_id, {"status": "paid", "paid_at": store.utcnow()})


@router.post("/{fine_id}/waive", response_model=FineOut)
def waive_fine(fine_id: int, db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    fine = store.get(db, "fines", fine_id)
    if not fine:
        raise HTTPException(status_code=404, detail="Fine not found")
    return store.update(db, "fines", fine_id, {"status": "waived"})
