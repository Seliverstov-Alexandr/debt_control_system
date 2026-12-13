from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from backend.app.models.invoice import Invoice
from backend.app.models.contract import Contract
from backend.app.models.counterparty import Counterparty

from backend.app.services.debt_service import get_invoice_debt_info
from backend.app.services.forecast_service import predict_nonpayment_probability

def get_expected_receipts(
    session: Session,
    calculation_date: date
) -> dict:
    
    ##Формирует прогноз ожидаемых поступлений по счетам со сроком оплаты в ближайшие 30 дней.   

    period_end = calculation_date + timedelta(days=30)

    invoices = (
        session.query(Invoice, Contract.counterparty_id, Counterparty.name)
        .join(Contract, Invoice.contract_id == Contract.id)
        .join(Counterparty, Contract.counterparty_id == Counterparty.id)
        .filter(
            Invoice.due_date > calculation_date,
            Invoice.due_date <= period_end
        )
        .order_by(Invoice.due_date)
        .all()
    )

    result = []
    total_expected_receipts = Decimal("0.00")
    for invoice, counterparty_id, counterparty_name in invoices:

        ## Получаем остаток задолженности на дату отчёта.
        debt_info = get_invoice_debt_info(
            session,
            invoice.id,
            calculation_date
        )

        balance = debt_info["balance"]

        ## Не включаем полностью оплаченные счета.
        if balance <= Decimal("0.00"):
            continue

        try:
            prediction = predict_nonpayment_probability(
                session=session,
                counterparty_id=counterparty_id,
                invoice_amount=invoice.amount,
                issue_date=invoice.issue_date,
                due_date=invoice.due_date,
                calculation_date=calculation_date
            )

            ## Модель прогнозирует вероятность неоплаты.
            nonpayment_probability = Decimal(
                str(prediction["nonpayment_probability"])
            )

            ## Для отчёта рассчитываем вероятность оплаты.
            payment_probability = (
                Decimal("100.00") - nonpayment_probability
            )

            expected_amount = (
                balance * payment_probability / Decimal("100.00")
            ).quantize(Decimal("0.01"))

            total_expected_receipts += expected_amount

        except ValueError:
            payment_probability = None
            expected_amount = None

        result.append({
            "counterparty_id": counterparty_id,
            "counterparty_name": counterparty_name,
            "invoice_number": invoice.number,
            "balance": balance,
            "payment_probability": payment_probability,
            "expected_amount": expected_amount
        })
    return {
        "calculation_date": calculation_date,
        "period_end": period_end,
        "forecast_period_days": 30,
        "total_expected_receipts": total_expected_receipts.quantize(
            Decimal("0.01")
        ),
        "invoice_count": len(result),
        "invoices": result
    }
