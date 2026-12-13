from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.core.database import Base

class Counterparty(Base):
    __tablename__ = "counterparties"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    inn: Mapped[str] = mapped_column(String(12), unique=True, index=True, nullable=False)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    kpp: Mapped[str | None] = mapped_column(String(9), nullable=True)
    address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    contact_person: Mapped[str | None] = mapped_column(String(100), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    email: Mapped[str | None] = mapped_column(String(100), nullable=True)
    ## Связь с договорами
    contracts: Mapped[list["Contract"]] = relationship(back_populates="counterparty")
    ## Связь с рисками
    risk_scores: Mapped[list["RiskScore"]] = relationship(back_populates="counterparty")
