
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from backend.app.models.counterparty import Counterparty
from backend.app.models.contract import Contract
from backend.app.models.invoice import Invoice
from backend.app.models.debt_snapshot import DebtSnapshot
from backend.app.services.debt_service import get_overdue_debt_info


## Формирование задолженности всех контрагентов на выбранную дату
def create_debt_snapshots(
    session: Session,
    snapshot_date: date
) -> list[DebtSnapshot]:

    counterparties = session.query(Counterparty).all()
    snapshots = []

    for counterparty in counterparties:
        invoices = (
            session.query(Invoice)
            .join(
                Contract,
                Invoice.contract_id == Contract.id
            )
            .filter(
                Contract.counterparty_id == counterparty.id,
                Invoice.issue_date <= snapshot_date
            )
            .all()
        )

        total_debt = Decimal("0.00")
        overdue_debt = Decimal("0.00")

        # Рассчитываем задолженность по каждому счету
        for invoice in invoices:
            debt_info = get_overdue_debt_info(
                session,
                invoice.id,
                snapshot_date
            )

            total_debt += debt_info["balance"]
            overdue_debt += debt_info["overdue_amount"]

        ## Проверяем наличие снимка за выбранную дату
        snapshot = (
            session.query(DebtSnapshot)
            .filter(
                DebtSnapshot.snapshot_date == snapshot_date,
                DebtSnapshot.counterparty_id == counterparty.id
            )
            .first()
        )

        if snapshot is None:
            snapshot = DebtSnapshot(
                snapshot_date=snapshot_date,
                counterparty_id=counterparty.id,
                total_debt=total_debt,
                overdue_debt=overdue_debt
            )
            session.add(snapshot)
        else:
            snapshot.total_debt = total_debt
            snapshot.overdue_debt = overdue_debt

        snapshots.append(snapshot)

    return snapshots

