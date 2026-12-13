
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session, selectinload

from backend.app.models.counterparty import Counterparty
from backend.app.models.invoice import Invoice
from backend.app.models.contract import Contract


# Весовые коэффициенты факторов
WEIGHTS = {
    "payment_history": Decimal("0.35"),
    "industry": Decimal("0.15"),
    "debt": Decimal("0.20"),
    "overdue": Decimal("0.30"),
}


# Оценка риска по истории оплат
def get_overdue_share_score(overdue_share: Decimal) -> int:
    if overdue_share < 0 or overdue_share > 100:
        raise ValueError("Доля просрочки должна быть от 0 до 100")

    if overdue_share == 0:
        return 0
    elif overdue_share <= 25:
        return 25
    elif overdue_share <= 50:
        return 50
    elif overdue_share <= 75:
        return 75
    return 100


# Оценка риска по отрасли
def get_industry_score(industry: str | None) -> int:
    industry_scores = {
        "информационные технологии": 40,
        "оптовая торговля": 50,
        "производство": 40,
        "строительство": 80,
        "сфера услуг": 50,
        "транспорт и логистика": 70,
        "энергетика": 60,
    }

    if not industry:
        return 50

    return industry_scores.get(industry.strip().lower(), 50)


#№ Оценка риска по размеру задолженности
def get_debt_score(debt: Decimal) -> int:
    if debt <= 0:
        return 0
    elif debt <= Decimal("100000"):
        return 10
    elif debt <= Decimal("500000"):
        return 30
    elif debt <= Decimal("1000000"):
        return 60
    return 100


## Оценка риска по максимальным дням просрочки
def get_duration_score(max_overdue_days: int) -> int:
    if max_overdue_days < 0:
        raise ValueError("Количество дней просрочки не может быть меньше 0")

    if max_overdue_days == 0:
        return 0
    elif max_overdue_days <= 15:
        return 20
    elif max_overdue_days <= 30:
        return 40
    elif max_overdue_days <= 60:
        return 70
    return 100


## Расчёт итогового балла риска
def calculate_risk_score(
    history_score: int,
    industry_score: int,
    debt_score: int,
    overdue_score: int,
) -> int:
    score = (
        Decimal(history_score) * WEIGHTS["payment_history"]
        + Decimal(industry_score) * WEIGHTS["industry"]
        + Decimal(debt_score) * WEIGHTS["debt"]
        + Decimal(overdue_score) * WEIGHTS["overdue"]
    )

    return int(score.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


## Определение уровня риска
def get_risk_level(score: int) -> str:
    if score < 30:
        return "Низкий"
    elif score < 60:
        return "Средний"
    return "Высокий"


## Расчёт скоринга контрагента
def get_counterparty_scoring(
    session: Session,
    counterparty_id: int,
    calculation_date: date | None = None,
) -> dict:

    calculation_date = calculation_date or date.today()

    counterparty = (
        session.query(Counterparty)
        .filter(Counterparty.id == counterparty_id)
        .first()
    )

    if counterparty is None:
        raise ValueError("Контрагент не найден")

    invoices = (
        session.query(Invoice)
        .join(Contract, Invoice.contract_id == Contract.id)
        .options(selectinload(Invoice.payments))
        .filter(Contract.counterparty_id == counterparty_id)
        .all()
    )

    paid_invoice_count = 0
    overdue_invoice_count = 0
    total_debt = Decimal("0.00")
    max_overdue_days = 0

    for invoice in invoices:
        paid_amount = sum(
            (
                payment.amount
                for payment in invoice.payments
                if payment.payment_date <= calculation_date
            ),
            Decimal("0.00"),
        )

        balance = max(invoice.amount - paid_amount, Decimal("0.00"))

        total_debt += balance

        if balance > 0 and invoice.due_date < calculation_date:
            overdue_days = (calculation_date - invoice.due_date).days
            max_overdue_days = max(max_overdue_days, overdue_days)

        ## История учитывает только счета,
        ## срок оплаты которых уже наступил
        if invoice.due_date >= calculation_date:
            continue

        if paid_amount >= invoice.amount:
            paid_invoice_count += 1

            settlement_date = min(
                (
                    payment.payment_date
                    for payment in invoice.payments
                    if payment.payment_date <= calculation_date
                ),
                default=None,
            )

            ## Определяем фактическую дату полного погашения
            accumulated = Decimal("0.00")
            settlement_date = None

            for payment in sorted(
                invoice.payments,
                key=lambda p: p.payment_date
            ):
                if payment.payment_date > calculation_date:
                    continue

                accumulated += payment.amount

                if accumulated >= invoice.amount:
                    settlement_date = payment.payment_date
                    break

            if settlement_date and settlement_date > invoice.due_date:
                overdue_invoice_count += 1

    ## История оплат
    if paid_invoice_count > 0:
        overdue_share = (
            Decimal(overdue_invoice_count)
            * Decimal("100")
            / Decimal(paid_invoice_count)
        )

        overdue_share = overdue_share.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

        history_score = get_overdue_share_score(overdue_share)
        history_status = "success"
    else:
        overdue_share = None
        history_score = 50
        history_status = "insufficient_data"

    ## Оценки остальных факторов
    industry_score = get_industry_score(counterparty.industry)
    debt_score = get_debt_score(total_debt)
    overdue_score = get_duration_score(max_overdue_days)

    risk_score = calculate_risk_score(
        history_score,
        industry_score,
        debt_score,
        overdue_score,
    )

    return {
        "counterparty_id": counterparty_id,
        "status": "success",
        "risk_score": risk_score,
        "risk_level": get_risk_level(risk_score),
        "total_debt": float(total_debt),
        "paid_invoice_count": paid_invoice_count,
        "overdue_invoice_count": overdue_invoice_count,
        "overdue_share_percent": (
            float(overdue_share) if overdue_share is not None else None
        ),
        "max_overdue_days": max_overdue_days,
        "factors": {
            "payment_history": {
                "score": history_score,
                "weight": 35,
                "status": history_status,
            },
            "industry": {
                "score": industry_score,
                "weight": 15,
                "value": counterparty.industry,
            },
            "debt": {
                "score": debt_score,
                "weight": 20,
            },
            "overdue": {
                "score": overdue_score,
                "weight": 30,
            },
        },
    }
