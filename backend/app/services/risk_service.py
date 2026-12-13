from datetime import date
from decimal import Decimal
from sqlalchemy.orm import Session
from backend.app.models.contract import Contract
from backend.app.models.invoice import Invoice
from backend.app.models.counterparty import Counterparty
from backend.app.models.risk_score import RiskScore
from backend.app.services.debt_service import get_overdue_debt_info
from backend.app.services.scoring_service import calculate_risk_score

## Уровень риска в соответствии с итоговым баллом
def get_risk_level(score: int)-> str:
    if score < 0 or score > 100:
        raise ValueError("Оценка не должна быть меньше 0 или больше 100")
    elif score <= 30:
        return "Низкий"
    elif score <= 60:
        return "Средний"
    else:
        return "Высокий"

## Рассчет итогового балла и уровня риска с последующим сохранением результатов в БД
def calculate_counterparty_risk(session: Session, counterparty_id: int, calculation_date: date)-> dict:
    counterparty = session.query(Counterparty).filter(Counterparty.id == counterparty_id).first()
    if counterparty is None:
        raise ValueError(f"Контрагент с ID {counterparty_id} не найден")
    invoices = session.query(Invoice).join(Contract).filter(Contract.counterparty_id == counterparty_id).all()
    total_debt = Decimal("0.00")
    overdue_debt = Decimal("0.00")
    max_overdue_days = 0
    for invoice in invoices:
        overdue_info = get_overdue_debt_info(session,invoice.id,calculation_date)
        total_debt += overdue_info["balance"]
        overdue_debt += overdue_info["overdue_amount"]
        if overdue_info["overdue_amount"] > 0:
            max_overdue_days = max(max_overdue_days, overdue_info["overdue_days"])
    if total_debt > 0:
        overdue_share = (overdue_debt / total_debt * Decimal("100")).quantize(Decimal("0.01"))
    else:
        overdue_share = Decimal("0.00")
    score = calculate_risk_score(overdue_share, max_overdue_days)
    risk_level = get_risk_level(score)
    risk_record = RiskScore(counterparty_id=counterparty_id, score=score, risk_level=risk_level)
    session.add(risk_record)
    session.commit()
    session.refresh(risk_record)
    return{
        "counterparty_id": counterparty.id,
        "counterparty_name": counterparty.name,
        "total_debt": total_debt,
        "overdue_debt": overdue_debt,
        "overdue_share": overdue_share,
        "max_overdue_days": max_overdue_days,
        "score": risk_record.score,
        "risk_level": risk_record.risk_level,
        "calculated_at": risk_record.calculated_at
    }
