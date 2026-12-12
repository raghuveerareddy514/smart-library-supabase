"""Notification helper — creates in-app notifications for a student (backend-agnostic)."""
from app.db import store


def notify(db, student_id: int, title: str, message: str, type: str = "info"):
    return store.insert(db, "notifications", {
        "student_id": student_id,
        "title": title,
        "message": message,
        "type": type,
        "is_read": False,
        "created_at": store.utcnow(),
    })
