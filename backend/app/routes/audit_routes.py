from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas, auth
from ..database import get_db
from ..audit import verify_chain

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/document/{doc_id}", response_model=list[schemas.AuditLogOut])
def document_audit_trail(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return (
        db.query(models.AuditLog)
        .filter(models.AuditLog.document_id == doc_id)
        .order_by(models.AuditLog.id.asc())
        .all()
    )


@router.get("/all", response_model=list[schemas.AuditLogOut])
def all_audit_records(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_roles(["administrator", "auditor"])),
):
    return db.query(models.AuditLog).order_by(models.AuditLog.id.desc()).limit(200).all()


@router.get("/verify-chain", response_model=schemas.ChainVerifyResult)
def verify_audit_chain(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_roles(["administrator", "auditor"])),
):
    ok, total, broken_id, message = verify_chain(db)
    return schemas.ChainVerifyResult(
        chain_intact=ok, total_records=total, broken_at_record_id=broken_id, message=message
    )
