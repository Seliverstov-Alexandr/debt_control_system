from datetime import date
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class InvoiceBase(BaseModel):
    contract_id: int = Field(gt=0)
    number: str = Field(min_length=1, max_length=50)
    amount: Decimal = Field(
        gt=0,
        max_digits=15,
        decimal_places=2
    )
    issue_date: date
    due_date: date

    @field_validator("number")
    @classmethod
    def validate_number(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Укажите номер счёта")
        return value

    @model_validator(mode="after")
    def validate_dates(self):
        if self.due_date < self.issue_date:
            raise ValueError(
                "Срок оплаты не может быть раньше даты выставления"
            )
        return self


class InvoiceCreate(InvoiceBase):
    pass


class InvoiceRead(InvoiceBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
