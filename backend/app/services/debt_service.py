from decimal import Decimal
from datetime import date
from sqlalchemy import func
from sqlalchemy.orm import Session
from backend.app.models.payment import Payment
from backend.app.models.invoice import Invoice

def calculate_invoice_balance(session: Session, invoice_id: int) -> Decimal:
    ## Расчет остатка задолженности по счету
    invoice = (session.query(Invoice).filter(Invoice.id == invoice_id).first())
    if invoice is None:
        raise ValueError(f"Счет с ID {invoice_id} не найден")
    paid_amount = (session.query(func.coalesce(func.sum(Payment.amount), 0)).filter(Payment.invoice_id == invoice_id).scalar())
    balance = invoice.amount - Decimal(paid_amount)
    return max(balance, Decimal("0.00"))

## Статус оплаты счета
def get_payment_status(invoice_amount: Decimal, paid_amount: Decimal) -> str:
    if paid_amount <= Decimal("0.00"):
        return "Не оплачен"
    if  paid_amount >= invoice_amount:
        return "Оплачен"
    return "Частично оплачен"

## Полная информация о задоленности по счету
def get_invoice_debt_info(session: Session, invoice_id: int, calculation_date: date | None = None) -> dict:
    invoice = (session.query(Invoice).filter(Invoice.id == invoice_id).first())
    if invoice is None:
        raise ValueError(f"Счет с ID {invoice_id} не найден")

    ## Сумма платежей на выбранную дату
    payment_query = (session.query(func.coalesce(func.sum(Payment.amount), 0)).filter(Payment.invoice_id == invoice_id))
    if calculation_date is not None:
        payment_query = payment_query.filter(Payment.payment_date <= calculation_date)
    paid_amount = Decimal(payment_query.scalar())
    status = get_payment_status(invoice.amount, paid_amount)
    balance = max(invoice.amount - paid_amount, Decimal("0.00"))
    return {
        "invoice_id": invoice.id,
        "invoice_number": invoice.number,
        "invoice_amount": invoice.amount,
        "paid_amount": paid_amount,
        "balance": balance,
        "status": status,
        "due_date": invoice.due_date
    }

## Информация о сумме и сроке просрочки оплаты по счету
def get_overdue_debt_info(session: Session, invoice_id: int, calculation_date: date)-> dict:
    debt_info = get_invoice_debt_info(session, invoice_id, calculation_date)
    ## Рассчет срока
    overdue_days = max((calculation_date - debt_info["due_date"]).days, 0)
    ## Рассчет суммы
    if debt_info["balance"] > Decimal("0.00") and overdue_days > 0:
        overdue_amount = debt_info["balance"]
    else:
        overdue_days = 0
        overdue_amount = Decimal("0.00")
    return {
        **debt_info,
        "overdue_amount": overdue_amount,
        "overdue_days": overdue_days,
        "is_overdue": overdue_amount > Decimal("0.00")
    }

def get_overdue_debt_info_bulk(
    session: Session,
    invoices: list[Invoice],
    calculation_date: date
) -> dict[int, dict]:

    if not invoices:
        return {}

    invoice_ids = [invoice.id for invoice in invoices]

    payment_rows = (
        session.query(
            Payment.invoice_id,
            func.coalesce(func.sum(Payment.amount), 0)
        )
        .filter(
            Payment.invoice_id.in_(invoice_ids),
            Payment.payment_date <= calculation_date
        )
        .group_by(Payment.invoice_id)
        .all()
    )

    paid_by_invoice = {
        invoice_id: Decimal(str(amount))
        for invoice_id, amount in payment_rows
    }

    result = {}

    for invoice in invoices:
        paid_amount = paid_by_invoice.get(
            invoice.id,
            Decimal("0.00")
        )

        balance = max(
            invoice.amount - paid_amount,
            Decimal("0.00")
        )

        overdue_days = max(
            (calculation_date - invoice.due_date).days,
            0
        )

        if balance > Decimal("0.00") and overdue_days > 0:
            overdue_amount = balance
        else:
            overdue_days = 0
            overdue_amount = Decimal("0.00")

        result[invoice.id] = {
            "invoice_id": invoice.id,
            "invoice_number": invoice.number,
            "invoice_amount": invoice.amount,
            "paid_amount": paid_amount,
            "balance": balance,
            "status": get_payment_status(
                invoice.amount,
                paid_amount
            ),
            "due_date": invoice.due_date,
            "overdue_amount": overdue_amount,
            "overdue_days": overdue_days,
            "is_overdue": overdue_amount > Decimal("0.00")
        }

    return result