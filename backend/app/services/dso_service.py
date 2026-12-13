from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from sqlalchemy import func
from sqlalchemy.orm import Session
from backend.app.models.invoice import Invoice
from backend.app.models.debt_snapshot import DebtSnapshot

## Расчет ОБЩЕГО показателья для предприятия
def calculate_dso( session: Session, start_date: date, end_date: date) -> Decimal:
    
    if start_date > end_date:
        raise ValueError("Начальная дата не может быть позже конечной")

    ## Наличие задолженности на начало и конец периода
    start_count = (session.query(DebtSnapshot).filter(DebtSnapshot.snapshot_date == start_date).count())
    end_count = (session.query(DebtSnapshot).filter(DebtSnapshot.snapshot_date == end_date).count())
    if start_count == 0 or end_count == 0:
        raise ValueError("Не найдены задолженности на начало или конец периода")

    ## Общая задолженность предприятия на начало периода
    start_debt = (session.query(func.sum(DebtSnapshot.total_debt)).filter(DebtSnapshot.snapshot_date == start_date).scalar())

    ##  Общая задолженность предприятия на конец периода
    end_debt = (session.query(func.sum(DebtSnapshot.total_debt)).filter(DebtSnapshot.snapshot_date == end_date).scalar())
    if start_debt is None or end_debt is None:
        raise ValueError("Не удалось определить задолженность за указанный период")

    ## Cредняя задолженность
    average_debt = (Decimal(start_debt) + Decimal(end_debt)) / Decimal("2")

    ## Сумма выставленных счетов за период
    total_revenue = (
    session.query(func.sum(Invoice.amount))
    .filter(
        Invoice.issue_date >= start_date,
        Invoice.issue_date <= end_date
    )
    .scalar()
)
    if total_revenue is None or total_revenue <= 0:
        raise ValueError("Выручка за период должна быть больше нуля")

    ## Количество календарных дней периода
    period_days = (end_date - start_date).days + 1

    ## Расчёт DSO
    dso = (average_debt / Decimal(total_revenue) * Decimal(period_days))
    return dso.quantize(Decimal("0.01"),rounding=ROUND_HALF_UP)
