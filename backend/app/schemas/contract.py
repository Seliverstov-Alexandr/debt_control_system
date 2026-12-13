from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ContractBase(BaseModel):
    counterparty_id: int = Field(gt=0)
    number: str = Field(min_length=1, max_length=50)
    date: date
    amount: Decimal = Field(gt=0, max_digits=15, decimal_places=2)
    manager_name: str | None = Field(default=None, max_length=100)

    @field_validator("number")
    @classmethod
    def validate_number(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Укажите номер договора")
        return value

    @field_validator("manager_name")
    @classmethod
    def validate_manager_name(cls, value):
        if value is not None:
            value = value.strip()
            return value or None
        return value


class ContractCreate(ContractBase):
    pass


class ContractRead(ContractBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
