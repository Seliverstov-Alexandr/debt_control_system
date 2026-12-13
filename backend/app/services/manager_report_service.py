
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from backend.app.models.contract import Contract
from backend.app.models.invoice import Invoice
from backend.app.services.debt_service import get_overdue_debt_info_bulk


def get_manager_report(
    session: Session,
    calculation_date: date
) -> list:

    managers = {}

    contracts = session.query(Contract).all()

    invoices = (
        session.query(Invoice)
        .join(Contract, Invoice.contract_id == Contract.id)
        .all()
    )

    debt_info_by_invoice = get_overdue_debt_info_bulk(
        session,
        invoices,
        calculation_date
    )

    for contract in contracts:
        manager_name = contract.manager_name or "Не назначен"

        if manager_name not in managers:
            managers[manager_name] = {
                "counterparty_ids": set(),
                "total_debt": Decimal("0.00"),
                "overdue_debt": Decimal("0.00")
            }

        managers[manager_name]["counterparty_ids"].add(
            contract.counterparty_id
        )

    for invoice in invoices:
        contract = next(
            (item for item in contracts if item.id == invoice.contract_id),
            None
        )

        if contract is None:
            continue

        manager_name = contract.manager_name or "Не назначен"
        debt_info = debt_info_by_invoice[invoice.id]

        managers[manager_name]["total_debt"] += debt_info["balance"]
        managers[manager_name]["overdue_debt"] += debt_info["overdue_amount"]

    result = []

    for manager_name, values in managers.items():
        result.append({
            "manager_name": manager_name,
            "counterparty_count": len(values["counterparty_ids"]),
            "total_debt": values["total_debt"],
            "overdue_debt": values["overdue_debt"]
        })

    result.sort(
        key=lambda item: item["total_debt"],
        reverse=True
    )

    return result
