from datetime import date
from decimal import Decimal
from pydantic import BaseModel, Field


class PaymentCreate(BaseModel):
    invoice_id: int = Field(gt=0)
    amount: Decimal = Field(
        gt=0,
        max_digits=15,
        decimal_places=2
    )
    payment_date: date


class PaymentRead(BaseModel):
    id: int
    invoice_id: int
    amount: Decimal
    payment_date: date

    class Config:
        from_attributes = True