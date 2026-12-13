from sqlalchemy import String, Date, Numeric, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import date as DateType
from decimal import Decimal
from backend.app.core.database import Base

class Contract(Base):
    __tablename__ = "contracts"
    __table_args__ = (CheckConstraint("amount>0", name="ck_contracts_amount_positive"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    counterparty_id: Mapped[int] = mapped_column(ForeignKey("counterparties.id", ondelete="RESTRICT"), nullable=False)
    number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    date: Mapped[DateType] = mapped_column(Date, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    manager_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    ## Связь с контрагентами
    counterparty: Mapped["Counterparty"] = relationship(back_populates="contracts")
    ## Связь со счетами
    invoices: Mapped[list["Invoice"]] = relationship(back_populates="contract")