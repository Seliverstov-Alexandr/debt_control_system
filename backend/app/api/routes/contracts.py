from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.contract import Contract
from backend.app.models.counterparty import Counterparty
from backend.app.schemas.contract import ContractCreate, ContractRead


router = APIRouter(
    prefix="/contracts",
    tags=["Договоры"]
)


@router.post("/", response_model=ContractRead)
def create_contract(
    contract_data: ContractCreate,
    db: Session = Depends(get_db)
):
    counterparty = db.query(Counterparty).filter(
        Counterparty.id == contract_data.counterparty_id
    ).first()

    if not counterparty:
        raise HTTPException(
            status_code=404,
            detail="Контрагент не найден"
        )

    existing_contract = db.query(Contract).filter(
        Contract.number == contract_data.number
    ).first()

    if existing_contract:
        raise HTTPException(
            status_code=400,
            detail="Договор с таким номером уже существует"
        )

    contract = Contract(**contract_data.model_dump())

    db.add(contract)
    db.commit()
    db.refresh(contract)

    return contract


@router.get("/counterparty/{counterparty_id}", response_model=list[ContractRead])
def get_counterparty_contracts(
    counterparty_id: int,
    db: Session = Depends(get_db)
):
    counterparty = db.query(Counterparty).filter(
        Counterparty.id == counterparty_id
    ).first()

    if not counterparty:
        raise HTTPException(
            status_code=404,
            detail="Контрагент не найден"
        )

    return db.query(Contract).filter(
        Contract.counterparty_id == counterparty_id
    ).order_by(Contract.date.desc()).all()
