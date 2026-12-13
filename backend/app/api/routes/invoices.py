
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.invoice import Invoice
from backend.app.models.contract import Contract
from backend.app.schemas.invoice import InvoiceCreate, InvoiceRead


router = APIRouter(prefix="/invoices", tags=["Счета"])


@router.post("/", response_model=InvoiceRead)
def create_invoice(
    invoice_data: InvoiceCreate,
    db: Session = Depends(get_db)
):
    # Проверяем существование договора
    contract = db.query(Contract).filter(
        Contract.id == invoice_data.contract_id
    ).first()

    if not contract:
        raise HTTPException(
            status_code=404,
            detail="Договор не найден"
        )

    # Проверяем уникальность номера счёта
    existing_invoice = db.query(Invoice).filter(
        Invoice.number == invoice_data.number
    ).first()

    if existing_invoice:
        raise HTTPException(
            status_code=400,
            detail="Счёт с таким номером уже существует"
        )

    invoice = Invoice(**invoice_data.model_dump())

    db.add(invoice)
    db.commit()
    db.refresh(invoice)

    return invoice


@router.get("/contract/{contract_id}", response_model=list[InvoiceRead])
def get_contract_invoices(
    contract_id: int,
    db: Session = Depends(get_db)
):
    contract = db.query(Contract).filter(
        Contract.id == contract_id
    ).first()

    if not contract:
        raise HTTPException(
            status_code=404,
            detail="Договор не найден"
        )

    return db.query(Invoice).filter(
        Invoice.contract_id == contract_id
    ).order_by(Invoice.issue_date.desc()).all()
