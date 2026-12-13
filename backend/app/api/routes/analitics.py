from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.models.debt_snapshot import DebtSnapshot
from backend.app.services.dso_service import calculate_dso
from backend.app.core.database import get_db
from backend.app.services.kpi_service import get_kpi
from backend.app.services.top_debtors_service import get_top_debtors
from backend.app.services.debt_trend_service import get_debt_trend
from backend.app.services.aging_service import get_aging_analysis
from backend.app.services.manager_report_service import get_manager_report
from backend.app.services.expected_receipts_service import get_expected_receipts

router = APIRouter(prefix="/analytics", tags=["Аналитика"])

@router.get("/dashboard")
def get_dashboard_analytics(
    calculation_date: date | None = None,
    db: Session = Depends(get_db)
):
    if calculation_date is None:
        calculation_date = date.today()

    kpi = get_kpi(db, calculation_date)
    top_debtors = get_top_debtors(db, calculation_date, limit=5)
    ## Определяем даты снимков задолженности
    start_date = db.query(
        func.min(DebtSnapshot.snapshot_date)
    ).scalar()

    end_date = db.query(
        func.max(DebtSnapshot.snapshot_date)
    ).filter(
        DebtSnapshot.snapshot_date <= calculation_date
    ).scalar()

    dso = None
    debt_trend = []
    if start_date is not None and end_date is not None:
        dso = calculate_dso(db, start_date, end_date)
        debt_trend = get_debt_trend(db, start_date, end_date)


    return {
        "calculation_date": calculation_date,
        "kpi": kpi,
        "top_debtors": top_debtors,
        "dso": dso,
        "debt_trend": debt_trend
    }

@router.get("/aging")
def get_aging_analytics(
    calculation_date: date | None = None,
    db: Session = Depends(get_db)
):
    if calculation_date is None:
        calculation_date = date.today()

    return get_aging_analysis(db, calculation_date)

@router.get("/managers")
def get_manager_analytics(
    calculation_date: date | None = None,
    db: Session = Depends(get_db)
):
    if calculation_date is None:
        calculation_date = date.today()

    return {
        "calculation_date": calculation_date,
        "managers": get_manager_report(db, calculation_date)
    }

@router.get("/expected-receipts")
def get_expected_receipts_analytics(
    calculation_date: date | None = None,
    db: Session = Depends(get_db)
):
    if calculation_date is None:
        calculation_date = date.today()

    return get_expected_receipts(db, calculation_date)