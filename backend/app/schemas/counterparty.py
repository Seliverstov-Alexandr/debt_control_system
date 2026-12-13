import re
from typing import Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    EmailStr,
)


class CounterpartyBase(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    inn: str
    kpp: Optional[str] = None
    address: Optional[str] = Field(default=None, max_length=255)
    contact_person: Optional[str] = Field(default=None, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)
    email: Optional[EmailStr] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Укажите наименование контрагента")

        return value

    @field_validator("inn")
    @classmethod
    def validate_inn(cls, value):
        value = value.strip()

        if not value.isdigit() or len(value) not in (10, 12):
            raise ValueError("ИНН должен содержать 10 или 12 цифр")

        return value

    @field_validator("kpp")
    @classmethod
    def validate_kpp(cls, value):
        if value is None or not value.strip():
            return None

        value = value.strip()

        if not re.fullmatch(r"\d{9}", value):
            raise ValueError("КПП должен содержать 9 цифр")

        return value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value):
        if value is None or not value.strip():
            return None

        value = value.strip()

        if not re.fullmatch(r"[+0-9()\- ]{7,20}", value):
            raise ValueError("Проверьте формат номера телефона")

        digits = re.sub(r"\D", "", value)

        if len(digits) < 10 or len(digits) > 15:
            raise ValueError("Телефон должен содержать от 10 до 15 цифр")

        return value

    @field_validator("address", "contact_person")
    @classmethod
    def validate_optional_text(cls, value):
        if value is not None:
            value = value.strip()
            return value or None

        return value


class CounterpartyCreate(CounterpartyBase):
    pass

class CounterpartyUpdate(BaseModel):
    contact_person: Optional[str] = Field(default=None, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)
    email: Optional[EmailStr] = None

    @field_validator("contact_person")
    @classmethod
    def validate_contact_person(cls, value):
        if value is not None:
            value = value.strip()
            return value or None

        return value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value):
        if value is None or not value.strip():
            return None

        value = value.strip()

        if not re.fullmatch(r"[+0-9()\- ]{7,20}", value):
            raise ValueError("Проверьте формат номера телефона")

        digits = re.sub(r"\D", "", value)

        if len(digits) < 10 or len(digits) > 15:
            raise ValueError("Телефон должен содержать от 10 до 15 цифр")

        return value

class CounterpartyRead(CounterpartyBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
