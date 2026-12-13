from datetime import date
from sqlalchemy import func
from sqlalchemy.orm import Session
from backend.app.models.debt_snapshot import DebtSnapshot

## Получение динамики задолженности предприятия за период
def get_debt_trend(session: Session,start_date: date,end_date: date) -> list[dict]:
    if start_date > end_date:
        raise ValueError("Начальная дата не может быть позже конечной")
    results = (
        session.query(DebtSnapshot.snapshot_date, func.sum(DebtSnapshot.total_debt).label("total_debt"), func.sum(DebtSnapshot.overdue_debt).label("overdue_debt")).filter(
        DebtSnapshot.snapshot_date >= start_date, DebtSnapshot.snapshot_date <= end_date).group_by(DebtSnapshot.snapshot_date).order_by(DebtSnapshot.snapshot_date).all())
    return [
        {
            "date": row.snapshot_date,
            "total_debt": row.total_debt,
            "overdue_debt": row.overdue_debt
        }
        for row in results
    ]
