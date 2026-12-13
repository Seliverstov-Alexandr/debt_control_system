from datetime import date
from decimal import Decimal
from sqlalchemy import (Date,Numeric,ForeignKey,CheckConstraint,UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.core.database import Base

class DebtSnapshot(Base):
    __tablename__ = "debt_snapshots"

    __table_args__ = (
        CheckConstraint("total_debt >= 0",name="ck_debt_snapshots_total_debt_nonnegative"),
        CheckConstraint("overdue_debt >= 0",name="ck_debt_snapshots_overdue_debt_nonnegative"),
        CheckConstraint("overdue_debt <= total_debt",name="ck_debt_snapshots_overdue_not_greater_than_total"),
        UniqueConstraint("snapshot_date","counterparty_id",name="uq_debt_snapshots_date_counterparty")
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    snapshot_date: Mapped[date] = mapped_column(Date,nullable=False)
    counterparty_id: Mapped[int] = mapped_column(ForeignKey("counterparties.id", ondelete="RESTRICT"),nullable=False)
    total_debt: Mapped[Decimal] = mapped_column(Numeric(15, 2),nullable=False)
    overdue_debt: Mapped[Decimal] = mapped_column(Numeric(15, 2),nullable=False)
    counterparty: Mapped["Counterparty"] = relationship()