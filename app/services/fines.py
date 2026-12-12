"""Fine calculation helpers."""
from datetime import date, datetime, timezone

from app.core.config import settings


def compute_due_date(issued_on: datetime) -> date:
    """Due date = issue date + LOAN_PERIOD_DAYS."""
    return (issued_on + timedelta_days(settings.LOAN_PERIOD_DAYS)).date()


def timedelta_days(days: int):
    from datetime import timedelta
    return timedelta(days=days)


def compute_fine(return_date: date, due_date: date) -> tuple[int, float]:
    """Return (days_late, fine_amount). 0 if not late."""
    if return_date <= due_date:
        return 0, 0.0
    days_late = (return_date - due_date).days
    return days_late, round(days_late * settings.FINE_PER_DAY_RUPEES, 2)
