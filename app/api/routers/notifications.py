"""Notifications router (via store)."""
from fastapi import APIRouter, Depends, HTTPException

from app.db.database import get_db
from app.db import store
from app.schemas.schemas import NotificationOut, Msg
from app.core.deps import get_current_user

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationOut])
def list_my_notifications(db=Depends(get_db), user=Depends(get_current_user)):
    items = store.find(db, "notifications", student_id=user.id)
    items.sort(key=lambda n: n.created_at, reverse=True)
    return items[:50]


@router.get("/unread-count")
def unread_count(db=Depends(get_db), user=Depends(get_current_user)):
    items = store.find(db, "notifications", student_id=user.id)
    return {"unread": sum(1 for n in items if not n.is_read)}


@router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_read(notification_id: int, db=Depends(get_db), user=Depends(get_current_user)):
    n = store.get(db, "notifications", notification_id)
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    if n.student_id != user.id and user.role not in ("librarian", "admin"):
        raise HTTPException(status_code=403, detail="Not allowed")
    return store.update(db, "notifications", notification_id, {"is_read": True})


@router.post("/read-all", response_model=Msg)
def mark_all_read(db=Depends(get_db), user=Depends(get_current_user)):
    for n in store.find(db, "notifications", student_id=user.id):
        if not n.is_read:
            store.update(db, "notifications", n.id, {"is_read": True})
    return Msg(message="All notifications marked read")
