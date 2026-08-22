import json
import uuid
import datetime
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy import func

from .. import models, schemas, auth
from ..database import get_db
from ..config import STORAGE_DIR
from ..crypto_utils import sha256_bytes, encrypt_bytes, decrypt_bytes
from ..text_extract import extract_text
from ..ai.classify import classify_text
from ..ai.sensitive_detect import detect_sensitive_entities, sensitivity_score
from ..risk import compute_risk_score, risk_level
from ..audit import append_log

router = APIRouter(prefix="/documents", tags=["documents"])

# Roles that are read-only over documents (audit/oversight, not case work)
DOWNLOAD_BLOCKED_ROLES = {"auditor"}


@router.post("/upload", response_model=schemas.DocumentOut)
async def upload_document(
    file: UploadFile = File(...),
    case_id: str = Form(default=""),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    if current_user.role == "auditor":
        raise HTTPException(403, "Auditors have read-only access and cannot upload documents.")

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(400, "Empty file")

    # 1. Hash generation (integrity fingerprint of the ORIGINAL plaintext)
    file_hash = sha256_bytes(raw_bytes)

    # 2. AI classification + sensitive info detection (on extracted text)
    text = extract_text(file.filename, raw_bytes)
    category, confidence = classify_text(text)
    entities = detect_sensitive_entities(text)
    sens_score = sensitivity_score(entities)

    # 3. Encryption at rest (AES-256-GCM)
    encrypted_blob = encrypt_bytes(raw_bytes)
    stored_name = f"{uuid.uuid4().hex}.enc"
    stored_path = STORAGE_DIR / stored_name
    stored_path.write_bytes(encrypted_blob)

    # 4. Risk score
    risk = compute_risk_score(sensitivity=sens_score, category=category)

    doc = models.Document(
        filename=file.filename,
        stored_path=str(stored_path),
        sha256_hash=file_hash,
        category=category,
        category_confidence=confidence,
        sensitive_entities=json.dumps(entities),
        risk_score=risk,
        uploader_id=current_user.id,
        case_id=case_id or None,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # 5. Chain-of-custody / audit trail entries
    append_log(db, action="Document Uploaded", user=current_user, document_id=doc.id,
               details=f"filename={file.filename}")
    append_log(db, action="Hash Generated", user=current_user, document_id=doc.id,
               details=f"sha256={file_hash}")
    append_log(db, action="Document Encrypted", user=current_user, document_id=doc.id,
               details="AES-256-GCM")
    append_log(db, action="Metadata Updated", user=current_user, document_id=doc.id,
               details=f"category={category} confidence={confidence:.2f} risk={risk} ({risk_level(risk)})")

    return doc


@router.get("", response_model=list[schemas.DocumentOut])
def list_documents(db: Session = Depends(get_db), current_user: models.User = Depends(auth.get_current_user)):
    return db.query(models.Document).order_by(models.Document.created_at.desc()).all()


@router.get("/{doc_id}/download")
def download_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    if current_user.role in DOWNLOAD_BLOCKED_ROLES:
        raise HTTPException(403, "Your role is read-only and cannot download documents.")

    doc = db.query(models.Document).filter(models.Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")

    with open(doc.stored_path, "rb") as f:
        encrypted_blob = f.read()

    try:
        plaintext = decrypt_bytes(encrypted_blob)
    except Exception:
        append_log(db, action="Decryption Failed", user=current_user, document_id=doc.id,
                   details="Ciphertext authentication failed - possible tampering of stored file")
        raise HTTPException(500, "Decryption failed - the stored file may have been corrupted or tampered with.")

    recomputed_hash = sha256_bytes(plaintext)
    tampered = recomputed_hash != doc.sha256_hash

    doc.tampered_flag = 1 if tampered else 0
    db.commit()

    # Risk score recalculated for THIS access event (recent access count for behaviour signal)
    recent_count = db.query(func.count(models.AuditLog.id)).filter(
        models.AuditLog.document_id == doc.id,
        models.AuditLog.action == "Document Accessed",
        models.AuditLog.timestamp >= datetime.datetime.utcnow() - datetime.timedelta(hours=1),
    ).scalar()

    entities = json.loads(doc.sensitive_entities or "{}")
    sens = sensitivity_score(entities)
    risk = compute_risk_score(sensitivity=sens, category=doc.category, recent_access_count=recent_count)

    append_log(db, action="Document Accessed", user=current_user, document_id=doc.id,
               details=f"risk={risk} ({risk_level(risk)})")

    if tampered:
        append_log(db, action="TAMPERING DETECTED", user=current_user, document_id=doc.id,
                   details=f"stored_hash={doc.sha256_hash} recomputed_hash={recomputed_hash}")
        raise HTTPException(409, detail={
            "message": "Integrity check FAILED - document hash mismatch. Possible tampering detected.",
            "stored_hash": doc.sha256_hash,
            "recomputed_hash": recomputed_hash,
        })

    append_log(db, action="Integrity Verified", user=current_user, document_id=doc.id)

    return Response(
        content=plaintext,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{doc.filename}"'},
    )


@router.post("/{doc_id}/verify", response_model=schemas.VerifyResult)
def verify_integrity(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    doc = db.query(models.Document).filter(models.Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")

    with open(doc.stored_path, "rb") as f:
        encrypted_blob = f.read()

    try:
        plaintext = decrypt_bytes(encrypted_blob)
        recomputed = sha256_bytes(plaintext)
        ok = recomputed == doc.sha256_hash
    except Exception:
        recomputed = "DECRYPTION_FAILED"
        ok = False

    doc.tampered_flag = 0 if ok else 1
    db.commit()

    append_log(
        db, action="Integrity Verified" if ok else "TAMPERING DETECTED",
        user=current_user, document_id=doc.id,
        details=f"stored_hash={doc.sha256_hash} recomputed_hash={recomputed}",
    )

    return schemas.VerifyResult(
        document_id=doc.id,
        integrity_ok=ok,
        stored_hash=doc.sha256_hash,
        recomputed_hash=recomputed,
        message="Document integrity verified." if ok else "TAMPERING DETECTED: hash mismatch!",
    )


@router.post("/{doc_id}/simulate-tamper")
def simulate_tamper(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.require_roles(["administrator"])),
):
    """
    DEMO-ONLY endpoint: flips a byte in the stored ciphertext so the next
    verify/download call demonstrates tamper detection. Administrator-only.
    Remove this endpoint entirely outside of a hackathon demo.
    """
    doc = db.query(models.Document).filter(models.Document.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")

    with open(doc.stored_path, "rb") as f:
        blob = bytearray(f.read())
    if len(blob) < 20:
        raise HTTPException(400, "File too small to simulate tampering")

    blob[-1] ^= 0xFF  # flip last byte -> breaks GCM auth tag / plaintext hash
    with open(doc.stored_path, "wb") as f:
        f.write(blob)

    append_log(db, action="Simulated Tamper (Demo)", user=current_user, document_id=doc.id,
               details="Byte flipped in stored ciphertext for demonstration purposes")

    return {"message": "Tampering simulated. Now call /verify or /download to see detection in action."}
