from datetime import date
from decimal import Decimal
from sqlalchemy import Date, Numeric, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from backend.app.core.database import Base

## Записи о выручке от реализации в кредит за выбранные периоды
class RevenueRecord(Base):
    __tablename__ = "revenue_records"
    __table_args__ = (CheckConstraint("amount > 0",name="ck_revenue_records_amount_positive"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    revenue_date: Mapped[date] = mapped_column(Date,nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2),nullable=False)