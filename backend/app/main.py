from fastapi import FastAPI
from backend.app.api.routes import counterparties, analitics, payments, contracts, invoices


app = FastAPI(
    title="Debt Control API",
    description="API для системы контроля дебиторской задолженности",
    version="1.0.0"
)
app.include_router(counterparties.router)
app.include_router(analitics.router)
app.include_router(payments.router)
app.include_router(contracts.router)
app.include_router(invoices.router)
@app.get("/")
def root():
    return {"message": "Debt Control API работает!"}