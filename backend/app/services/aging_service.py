
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from backend.app.models.invoice import Invoice
from backend.app.services.debt_service import get_overdue_debt_info


def get_aging_analysis(session: Session, calculation_date: date) -> dict:
    aging = {
        "Без просрочки": {
            "amount": Decimal("0.00"),
            "invoice_count": 0
        },
        "1-30": {
            "amount": Decimal("0.00"),
            "invoice_count": 0
        },
        "31-60": {
            "amount": Decimal("0.00"),
            "invoice_count": 0
        },
        "61-90": {
            "amount": Decimal("0.00"),
            "invoice_count": 0
        },
        "90+": {
            "amount": Decimal("0.00"),
            "invoice_count": 0
        }
    }

    invoices = session.query(Invoice).all()

    for invoice in invoices:
        debt_info = get_overdue_debt_info(
            session,
            invoice.id,
            calculation_date
        )

        balance = debt_info["balance"]

        if balance <= Decimal("0.00"):
            continue

        overdue_days = debt_info["overdue_days"]

        if overdue_days == 0:
            category = "Без просрочки"
        elif overdue_days <= 30:
            category = "1-30"
        elif overdue_days <= 60:
            category = "31-60"
        elif overdue_days <= 90:
            category = "61-90"
        else:
            category = "90+"

        aging[category]["amount"] += balance
        aging[category]["invoice_count"] += 1

    total_debt = sum(
        (item["amount"] for item in aging.values()),
        Decimal("0.00")
    )

    for item in aging.values():
        item["share_percent"] = round(
            float(item["amount"] / total_debt * 100),
            2
        ) if total_debt > 0 else 0.0

    return {
        "calculation_date": calculation_date,
        "total_debt": total_debt,
        "categories": aging
    }
