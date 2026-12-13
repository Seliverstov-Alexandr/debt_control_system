from sqlalchemy import Date, Numeric, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import date
from decimal import Decimal
from backend.app.core.database import Base

class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = CheckConstraint("amount > 0", name="ck_payments_amount_positive"),
    id: Mapped[int] = mapped_column(primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id", ondelete="RESTRICT"), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    payment_date: Mapped[date] = mapped_column(Date, nullable=False)
    ## Связь со счетом
    invoice: Mapped["Invoice"] = relationship(back_populates="payments")