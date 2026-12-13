
from collections import defaultdict
from datetime import date
from decimal import Decimal

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sqlalchemy.orm import Session

from backend.app.models.invoice import Invoice
from backend.app.models.contract import Contract
from backend.app.models.payment import Payment


# Признаки, на основе которых модель делает прогноз
FEATURES = [
    "invoice_amount",
    "payment_term_days",
    "history_count",
    "history_nonpayment_rate",
    "history_avg_invoice_amount",
]


def get_paid_amount_by_due_date(
    invoice_id: int,
    due_date: date,
    payments_by_invoice: dict,
) -> Decimal:
    """Возвращает сумму платежей по счёту, поступивших к сроку оплаты."""

    total = Decimal("0.00")

    for payment_amount, payment_date in payments_by_invoice.get(invoice_id, []):
        if payment_date <= due_date:
            total += payment_amount

    return total


def calculate_features(
    invoice_amount: Decimal,
    issue_date: date,
    due_date: date,
    history: list,
) -> dict:
    """Формирует признаки для прогнозирования неоплаты."""

    history_count = len(history)

    if history_count > 0:
        nonpayment_rate = (
            sum(item["nonpayment"] for item in history)
            / history_count
        )

        average_amount = (
            sum(item["amount"] for item in history)
            / history_count
        )
    else:
        nonpayment_rate = 0.0
        average_amount = 0.0

    return {
        "invoice_amount": float(invoice_amount),
        "payment_term_days": (due_date - issue_date).days,
        "history_count": history_count,
        "history_nonpayment_rate": nonpayment_rate,
        "history_avg_invoice_amount": average_amount,
    }


def prepare_training_data(
    session: Session,
    calculation_date: date,
):
    """Подготавливает исторические данные для обучения модели."""

    invoices = (
        session.query(Invoice, Contract.counterparty_id)
        .join(Contract, Invoice.contract_id == Contract.id)
        .order_by(Invoice.issue_date, Invoice.id)
        .all()
    )

    payments = session.query(Payment).all()

    payments_by_invoice = defaultdict(list)

    for payment in payments:
        payments_by_invoice[payment.invoice_id].append(
            (Decimal(payment.amount), payment.payment_date)
        )

    history_by_counterparty = defaultdict(list)

    training_features = []
    training_targets = []

    for invoice, counterparty_id in invoices:

        # Используем только счета, срок оплаты которых
        # наступил до даты выставления текущего счёта.
        previous_history = [
            item
            for item in history_by_counterparty[counterparty_id]
            if item["due_date"] < invoice.issue_date
        ]

        features = calculate_features(
            invoice.amount,
            invoice.issue_date,
            invoice.due_date,
            previous_history,
        )

        # В обучение включаем только счета,
        # срок оплаты которых уже наступил.
        if invoice.due_date < calculation_date:

            paid_amount = get_paid_amount_by_due_date(
                invoice.id,
                invoice.due_date,
                payments_by_invoice,
            )

            # 1 — не оплачен полностью к сроку.
            # 0 — оплачен полностью к сроку.
            target = int(paid_amount < invoice.amount)

            training_features.append(features)
            training_targets.append(target)

        # Сохраняем результат счёта в историю контрагента.
        paid_amount = get_paid_amount_by_due_date(
            invoice.id,
            invoice.due_date,
            payments_by_invoice,
        )

        history_by_counterparty[counterparty_id].append({
            "due_date": invoice.due_date,
            "amount": float(invoice.amount),
            "nonpayment": int(paid_amount < invoice.amount),
        })

    if len(training_features) < 20:
        raise ValueError(
            "Недостаточно исторических счетов для обучения модели. "
            "Необходимо не менее 20 счетов с наступившим сроком оплаты."
        )

    if len(set(training_targets)) < 2:
        raise ValueError(
            "Для обучения нужны оба варианта результата: "
            "оплата в срок и неоплата в срок."
        )

    X = pd.DataFrame(training_features, columns=FEATURES)
    y = training_targets

    return X, y


def train_forecast_model(
    session: Session,
    calculation_date: date | None = None,
):
    """Обучает модель логистической регрессии."""

    if calculation_date is None:
        calculation_date = date.today()

    X, y = prepare_training_data(session, calculation_date)

    model = Pipeline([
        ("scaler", StandardScaler()),
        ("logistic_regression", LogisticRegression(max_iter=1000)),
    ])

    model.fit(X, y)

    return model


def predict_nonpayment_probability(
    session: Session,
    counterparty_id: int,
    invoice_amount: Decimal,
    issue_date: date,
    due_date: date,
    calculation_date: date | None = None
    ) -> dict:

    ## Прогнозирует вероятность неоплаты нового счёта к установленной дате оплаты.

    if invoice_amount <= Decimal("0.00"):
        raise ValueError("Сумма счёта должна быть больше нуля.")

    if due_date < issue_date:
        raise ValueError("Срок оплаты не может быть раньше даты выставления.")

    ## Обучаем модель на исторических данных.
    model = train_forecast_model(
        session,
        calculation_date or issue_date
    )

    ## Получаем счета выбранного контрагента.
    invoices = (
        session.query(Invoice)
        .join(Contract, Invoice.contract_id == Contract.id)
        .filter(Contract.counterparty_id == counterparty_id)
        .order_by(Invoice.issue_date, Invoice.id)
        .all()
    )

    payments = session.query(Payment).all()

    payments_by_invoice = defaultdict(list)

    for payment in payments:
        payments_by_invoice[payment.invoice_id].append(
            (Decimal(payment.amount), payment.payment_date)
        )

    history = []

    for invoice in invoices:

        ## Учитываем только счета, срок оплаты которых
        ## наступил до выставления прогнозируемого счёта.
        if invoice.due_date >= issue_date:
            continue

        paid_amount = get_paid_amount_by_due_date(
            invoice.id,
            invoice.due_date,
            payments_by_invoice,
        )

        history.append({
            "due_date": invoice.due_date,
            "amount": float(invoice.amount),
            "nonpayment": int(paid_amount < invoice.amount),
        })

    #№ Формируем признаки нового счёта.
    features = calculate_features(
        invoice_amount,
        issue_date,
        due_date,
        history,
    )

    X_new = pd.DataFrame([features], columns=FEATURES)

    #№ Получаем вероятность класса 1 — неоплата в срок.
    probability = model.predict_proba(X_new)[0][
        list(model.classes_).index(1)
    ]

    probability_percent = round(float(probability) * 100, 2)

    if probability_percent < 30:
        risk_level = "Низкий"
    elif probability_percent < 60:
        risk_level = "Средний"
    else:
        risk_level = "Высокий"

    return {
        "counterparty_id": counterparty_id,
        "invoice_amount": invoice_amount,
        "history_count": len(history),
        "nonpayment_probability": probability_percent,
        "risk_level": risk_level,
    }
