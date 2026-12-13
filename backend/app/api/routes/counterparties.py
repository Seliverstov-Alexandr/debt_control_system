from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.models.counterparty import Counterparty
from backend.app.schemas.counterparty import CounterpartyCreate, CounterpartyRead, CounterpartyUpdate
from backend.app.models.contract import Contract
from backend.app.models.invoice import Invoice
from datetime import date
from decimal import Decimal
from backend.app.services.debt_service import (
    get_overdue_debt_info,
    get_overdue_debt_info_bulk
)
from backend.app.models.debt_snapshot import DebtSnapshot
from backend.app.services.scoring_service import get_counterparty_scoring
from backend.app.services.forecast_service import predict_nonpayment_probability

# Создание маршрутизатора для работы с контрагентами
router = APIRouter(
    prefix="/counterparties",
    tags=["Кнотрагенты"])

@router.post("/",response_model=CounterpartyRead, status_code=status.HTTP_201_CREATED)
def create_counterparty(counterparty_in: CounterpartyCreate, db: Session = Depends(get_db)):
    """
    Создание нового контрагента
    """

    # Проверка на существование контрагента с таким же ИНН
    existing_counterparty = db.query(Counterparty).filter(Counterparty.inn == counterparty_in.inn).first()
    if existing_counterparty:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Контрагент с таким ИНН уже существует")

    # Превращение Pydantic модели в SQLAlchemy модель
    new_counterparty = Counterparty(**counterparty_in.model_dump())

    # Сохранение нового контрагента в базе данных
    db.add(new_counterparty)
    db.commit()
    db.refresh(new_counterparty)

    return new_counterparty

@router.get("/", response_model=list[CounterpartyRead])
def get_counterparties(db: Session = Depends(get_db)):
    """
    Получение списка контрагентов.
    """

    counterparties = (
        db.query(Counterparty)
        .order_by(Counterparty.id)
        .all()
    )

    return counterparties

@router.get("/with-debt")
def get_counterparties_with_debt(db: Session = Depends(get_db)):
    """
    Получение контрагентов с финансовыми показателями.
    """

    calculation_date = date.today()

    counterparties = (
        db.query(Counterparty)
        .order_by(Counterparty.id)
        .all()
    )

    invoice_rows = (
        db.query(Invoice, Contract.counterparty_id)
        .join(Contract, Invoice.contract_id == Contract.id)
        .join(Counterparty, Contract.counterparty_id == Counterparty.id)
        .all()
    )

    invoices = [row[0] for row in invoice_rows]

    debt_info_by_invoice = get_overdue_debt_info_bulk(
        db,
        invoices,
        calculation_date
    )

    debt_by_counterparty = {
        counterparty.id: {
            "total_debt": Decimal("0.00"),
            "overdue_debt": Decimal("0.00")
        }
        for counterparty in counterparties
    }

    for invoice, counterparty_id in invoice_rows:
        debt_info = debt_info_by_invoice[invoice.id]

        debt_by_counterparty[counterparty_id]["total_debt"] += (
            debt_info["balance"]
        )

        debt_by_counterparty[counterparty_id]["overdue_debt"] += (
            debt_info["overdue_amount"]
        )

    result = []

    for counterparty in counterparties:
        debt = debt_by_counterparty[counterparty.id]

        total_debt = debt["total_debt"]
        overdue_debt = debt["overdue_debt"]

        result.append({
            "id": counterparty.id,
            "name": counterparty.name,
            "inn": counterparty.inn,
            "kpp": counterparty.kpp,
            "address": counterparty.address,
            "contact_person": counterparty.contact_person,
            "phone": counterparty.phone,
            "email": counterparty.email,
            "total_debt": float(total_debt),
            "overdue_debt": float(overdue_debt),
            "has_debt": total_debt > 0,
            "has_overdue": overdue_debt > 0,
        })

    return result

@router.get("/{counterparty_id}/scoring")
def get_counterparty_scoring_report(
    counterparty_id: int,
    db: Session = Depends(get_db)
):
    """
    Получение оценки риска контрагента.
    """

    counterparty = (
        db.query(Counterparty)
        .filter(Counterparty.id == counterparty_id)
        .first()
    )

    if counterparty is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Контрагент не найден"
        )

    return get_counterparty_scoring(
        db,
        counterparty_id
    )

@router.get("/{counterparty_id}/details")
def get_counterparty_details(
    counterparty_id: int,
    db: Session = Depends(get_db)
):
    """
    Получение подробной информации о контрагенте.
    """

    calculation_date = date.today()

    # Поиск контрагента
    counterparty = (
        db.query(Counterparty)
        .filter(Counterparty.id == counterparty_id)
        .first()
    )

    if counterparty is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Контрагент не найден"
        )

    # Список договоров
    contracts_data = []

    # Список счетов
    invoices_data = []

    # Список платежей
    payments_data = []

    total_debt = Decimal("0.00")
    overdue_debt = Decimal("0.00")

    for contract in counterparty.contracts:

        contracts_data.append({
            "id": contract.id,
            "number": contract.number,
            "date": contract.date,
            "amount": float(contract.amount),
            "manager_name": contract.manager_name
        })

        for invoice in contract.invoices:

            debt_info = get_overdue_debt_info(
                db,
                invoice.id,
                calculation_date
            )
            try:
                forecast = predict_nonpayment_probability(
                    session=db,
                    counterparty_id=counterparty.id,
                    invoice_amount=invoice.amount,
                    issue_date=invoice.issue_date,
                    due_date=invoice.due_date
                )

                forecast_probability = forecast["nonpayment_probability"]
                forecast_risk_level = forecast["risk_level"]

            except ValueError:
                forecast_probability = None
                forecast_risk_level = "Недостаточно данных"

            total_debt += debt_info["balance"]
            overdue_debt += debt_info["overdue_amount"]

            invoices_data.append({
                "id": invoice.id,
                "number": invoice.number,
                "contract_number": contract.number,
                "issue_date": invoice.issue_date,
                "due_date": invoice.due_date,
                "amount": float(invoice.amount),
                "paid_amount": float(debt_info["paid_amount"]),
                "balance": float(debt_info["balance"]),
                "status": debt_info["status"],
                "overdue_days": debt_info["overdue_days"],
                "overdue_amount": float(debt_info["overdue_amount"]),
                "forecast_probability": forecast_probability,
                "forecast_risk_level": forecast_risk_level
            })

            for payment in invoice.payments:
                payments_data.append({
                    "id": payment.id,
                    "invoice_number": invoice.number,
                    "payment_date": payment.payment_date,
                    "amount": float(payment.amount)
                })

    # История задолженности для графика
    snapshots = (
        db.query(DebtSnapshot)
        .filter(DebtSnapshot.counterparty_id == counterparty_id)
        .order_by(DebtSnapshot.snapshot_date)
        .all()
    )

    history_data = [
        {
            "date": snapshot.snapshot_date,
            "total_debt": float(snapshot.total_debt),
            "overdue_debt": float(snapshot.overdue_debt)
        }
        for snapshot in snapshots
    ]

    return {
        "id": counterparty.id,
        "name": counterparty.name,
        "inn": counterparty.inn,
        "kpp": counterparty.kpp,
        "industry": counterparty.industry,
        "address": counterparty.address,
        "contact_person": counterparty.contact_person,
        "phone": counterparty.phone,
        "email": counterparty.email,

        "total_debt": float(total_debt),
        "overdue_debt": float(overdue_debt),

        "contracts": contracts_data,
        "invoices": invoices_data,
        "payments": payments_data,
        "debt_history": history_data
    }

@router.patch("/{counterparty_id}/", response_model=CounterpartyRead)
def update_counterparty(
    counterparty_id: int,
    counterparty_data: CounterpartyUpdate,
    db: Session = Depends(get_db)
):
    """
    Редактирование контактных данных контрагента.
    """

    counterparty = (
        db.query(Counterparty)
        .filter(Counterparty.id == counterparty_id)
        .first()
    )

    if counterparty is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Контрагент не найден"
        )

    update_data = counterparty_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(counterparty, field, value)

    db.commit()
    db.refresh(counterparty)

    return counterparty