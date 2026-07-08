from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Company, FinancingOffer
from ..schemas import ForecastOut, FinancingOfferOut
from ..services import forecast_engine

router = APIRouter(prefix="/api/companies/{company_id}", tags=["financing"])


def _get_company(company_id: int, db: Session) -> Company:
    company = db.query(Company).filter(Company.id == company_id).first()
    if company is None:
        raise HTTPException(status_code=404, detail="Company not found")
    return company


@router.get("/forecast", response_model=ForecastOut)
def get_forecast(company_id: int, db: Session = Depends(get_db)):
    company = _get_company(company_id, db)
    result = forecast_engine.forecast_13_week(db, company)
    return {**result, "generated_at": datetime.utcnow()}


@router.get("/financing", response_model=FinancingOfferOut)
def get_financing_offer(company_id: int, db: Session = Depends(get_db)):
    company = _get_company(company_id, db)
    result = forecast_engine.underwrite(db, company)

    snapshot = FinancingOffer(
        company_id=company.id,
        generated_at=datetime.utcnow(),
        risk_score=result["risk_score"],
        tier=result["tier"],
        advance_rate=result["advance_rate"],
        fee_bps=result["fee_bps"],
        offered_limit=result["offered_limit"],
        reasons=",".join(result["reasons"]),
    )
    db.add(snapshot)
    db.commit()

    return {**result, "generated_at": snapshot.generated_at}
