from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..models import Job
from ..schemas import JobOut

router = APIRouter(prefix="/api/companies/{company_id}/jobs", tags=["jobs"])


@router.get("", response_model=list[JobOut])
def list_jobs(company_id: int, db: Session = Depends(get_db)):
    return (
        db.query(Job)
        .options(joinedload(Job.customer))
        .filter(Job.company_id == company_id)
        .order_by(Job.scheduled_date.desc())
        .limit(100)
        .all()
    )
