from sqlalchemy import String, Integer, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, timezone
from backend.app.core.database import Base
from backend.app.models.counterparty import Counterparty
class RiskScore(Base):
    __tablename__ = "risk_scores"
    __table_args__ = (CheckConstraint("score >= 0 AND score <= 100", name="ck_risk_score_range"),
    CheckConstraint("risk_level IN ('Низкий', 'Средний', 'Высокий')", name="ck_risk_level_valid"))
    id: Mapped[int] = mapped_column(primary_key=True)
    counterparty_id: Mapped[int] = mapped_column(ForeignKey("counterparties.id", ondelete="RESTRICT"), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False) #Будет от 0 до 100
    risk_level: Mapped[str] = mapped_column(String(20), nullable=False) #Будет "Низкий", "Средний" и "Высокий"
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    ## Связь с контрагентом
    counterparty: Mapped["Counterparty"] = relationship(back_populates="risk_scores")
