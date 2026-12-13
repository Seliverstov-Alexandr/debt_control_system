from sqlalchemy import String, Date, Numeric, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import date
from decimal import Decimal
from backend.app.models.contract import Contract
from backend.app.models.payment import Payment
from backend.app.core.database import Base

class Invoice(Base):
    __tablename__ = "invoices"
    __table_args__ = (CheckConstraint("amount > 0", name="ck_invoices_amount_positive"),
                      CheckConstraint("due_date >= issue_date", name="ck_invoices_date_valid"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    contract_id: Mapped[int] = mapped_column(ForeignKey("contracts.id", ondelete="RESTRICT"), nullable=False)
    number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    ## Срок оплаты
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    ## Связь с договором
    contract: Mapped["Contract"] = relationship(back_populates="invoices")
    ## Связь с платежами
    payments: Mapped[list["Payment"]] = relationship(back_populates="invoice")