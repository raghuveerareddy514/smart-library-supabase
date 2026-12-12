"""Students router — librarian-managed student records + self view (via store)."""
from fastapi import APIRouter, Depends, HTTPException, Query

from app.db.database import get_db
from app.db import store
from app.schemas.schemas import UserOut, Msg
from app.core.deps import get_current_user, require_role

router = APIRouter(prefix="/students", tags=["students"])


@router.get("", response_model=list[UserOut])
def list_students(
    q: str | None = Query(None),
    limit: int = Query(50, le=200),
    db=Depends(get_db),
    _=Depends(require_role("librarian", "admin")),
):
    students = [u for u in store.fetch_all(db, "users") if u.role == "student"]
    if q:
        ql = q.lower()
        students = [s for s in students
                    if ql in (s.full_name or "").lower() or ql in (s.roll_no or "").lower()]
    students.sort(key=lambda s: s.id)
    return students[:limit]


@router.get("/me", response_model=UserOut)
def my_profile(user=Depends(get_current_user)):
    return user


@router.get("/{student_id}", response_model=UserOut)
def get_student(student_id: int, db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    s = store.get(db, "users", student_id)
    if not s or s.role != "student":
        raise HTTPException(status_code=404, detail="Student not found")
    return s


@router.patch("/{student_id}/toggle-active", response_model=Msg)
def toggle_active(student_id: int, db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    s = store.get(db, "users", student_id)
    if not s:
        raise HTTPException(status_code=404, detail="User not found")
    new_state = not s.is_active
    store.update(db, "users", student_id, {"is_active": new_state})
    return Msg(message=f"User {'activated' if new_state else 'deactivated'}")


@router.get("/{student_id}/history")
def student_history(student_id: int, db=Depends(get_db), _=Depends(require_role("librarian", "admin"))):
    issues = store.find(db, "issues", student_id=student_id)
    fines = store.find(db, "fines", student_id=student_id)
    reservations = store.find(db, "reservations", student_id=student_id)
    return {
        "issues": len(issues),
        "active_issues": sum(1 for i in issues if i.status == "active"),
        "fines": len(fines),
        "unpaid_fines": sum(1 for f in fines if f.status == "unpaid"),
        "reservations": len(reservations),
    }
