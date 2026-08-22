from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from .. import models, auth
from ..database import get_db

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats")
def stats(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    total_docs = db.query(func.count(models.Document.id)).scalar()
    total_users = db.query(func.count(models.User.id)).scalar()
    total_audit = db.query(func.count(models.AuditLog.id)).scalar()
    tampered = db.query(func.count(models.Document.id)).filter(models.Document.tampered_flag == 1).scalar()

    by_category = dict(
        db.query(models.Document.category, func.count(models.Document.id))
        .group_by(models.Document.category)
        .all()
    )

    high_risk = db.query(func.count(models.Document.id)).filter(models.Document.risk_score >= 0.7).scalar()

    return {
        "total_documents": total_docs,
        "total_users": total_users,
        "total_audit_records": total_audit,
        "tampered_documents": tampered,
        "high_risk_documents": high_risk,
        "documents_by_category": by_category,
    }
