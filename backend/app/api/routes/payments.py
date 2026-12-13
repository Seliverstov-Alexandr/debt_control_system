from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import date

from backend.app.services.debt_snapshot_service import create_debt_snapshots
from backend.app.core.database import get_db
from backend.app.models.payment import Payment
from backend.app.models.invoice import Invoice
from backend.app.schemas.payment import PaymentCreate, PaymentRead
from backend.app.services.debt_service import calculate_invoice_balance


router = APIRouter(
    prefix="/payments",
    tags=["Платежи"]
)


@router.post("/", response_model=PaymentRead, status_code=status.HTTP_201_CREATED)
def create_payment(
    payment_data: PaymentCreate,
    db: Session = Depends(get_db)
):
    try:
        # Получаем счет с блокировкой строки
        invoice = (
            db.query(Invoice)
            .filter(Invoice.id == payment_data.invoice_id)
            .with_for_update()
            .first()
        )

        if invoice is None:
            raise HTTPException(
                status_code=404,
                detail="Счет не найден"
            )

        # Проверяем остаток задолженности
        balance = calculate_invoice_balance(
            db,
            payment_data.invoice_id
        )

        if payment_data.amount > balance:
            raise HTTPException(
                status_code=400,
                detail=f"Сумма платежа превышает остаток задолженности: {balance}"
            )

        # Создаем платеж
        payment = Payment(
            invoice_id=payment_data.invoice_id,
            amount=payment_data.amount,
            payment_date=payment_data.payment_date
        )

        db.add(payment)
        db.flush()

        # Обновляем снимки задолженности
        create_debt_snapshots(db, date.today())

        # Сохраняем платеж и снимки одной транзакцией
        db.commit()
        db.refresh(payment)

        return payment

    except Exception:
        db.rollback()
        raise