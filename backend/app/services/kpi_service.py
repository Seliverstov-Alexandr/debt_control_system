from datetime import date
from decimal import Decimal
from sqlalchemy.orm import Session
from backend.app.services.debt_service import (get_overdue_debt_info, get_invoice_debt_info)
from backend.app.models.invoice import Invoice

## Рассчет показателей дебиторской задолженности
def get_kpi(session: Session, calculation_date: date)-> dict:
    total_debt = Decimal("0.00")
    overdue_debt = Decimal("0.00")
    unpaid_invoices = 0
    overdue_invoices = 0
    invoices = session.query(Invoice).filter(Invoice.issue_date <= calculation_date).all()
    for invoice in invoices:
        overdue_info = get_overdue_debt_info(session, invoice.id, calculation_date)
        balance = overdue_info["balance"]
        overdue_amount = overdue_info["overdue_amount"]
        total_debt += balance
        overdue_debt += overdue_amount
        ## Считаем неоплаченные и просроченные счета
        if balance > 0:
            unpaid_invoices += 1
        if overdue_info["is_overdue"]:
            overdue_invoices += 1
    ## Рассчет доли просрочки
    if total_debt > 0:
        overdue_share = (overdue_debt / total_debt * Decimal("100")).quantize(Decimal("0.01"))
    else:
        overdue_share = Decimal("0.00")

## Возврат словаря с показателями
    return {
         "total_debt": total_debt,
         "overdue_debt": overdue_debt,
         "overdue_share": overdue_share,
         "unpaid_invoices": unpaid_invoices,
         "overdue_invoices": overdue_invoices
     }