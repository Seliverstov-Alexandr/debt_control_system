from datetime import date
from decimal import Decimal
from sqlalchemy.orm import Session
from backend.app.models.counterparty import Counterparty
from backend.app.models.contract import Contract
from backend.app.models.invoice import Invoice
from backend.app.services.debt_service import get_overdue_debt_info

## Пять крупнейших должников предприятия
def get_top_debtors(session: Session, calculation_date: date,limit: int = 5) -> list[dict]:
    if limit <= 0:
        raise ValueError("Количество должников должно быть больше нуля")
    counterparties = session.query(Counterparty).all()
    debtors = []
    for counterparty in counterparties:
        invoices = (
            session.query(Invoice).join(Contract, Invoice.contract_id == Contract.id).filter(Contract.counterparty_id == counterparty.id, Invoice.issue_date <= calculation_date).all())
        total_debt = Decimal("0.00")
        overdue_debt = Decimal("0.00")
        for invoice in invoices:
            debt_info = get_overdue_debt_info(session,invoice.id,calculation_date)
            total_debt += debt_info["balance"]
            overdue_debt += debt_info["overdue_amount"]
        if total_debt > Decimal("0.00"):
            debtors.append({
                "counterparty_id": counterparty.id,
                "counterparty_name": counterparty.name,
                "total_debt": total_debt,
                "overdue_debt": overdue_debt
            })
## Сортировка
    debtors.sort(
        key=lambda debtor: debtor["total_debt"],
        reverse=True
    )

    return debtors[:limit]
