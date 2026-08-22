"""
Tamper-evident, hash-chained audit log.

Every audit record's hash incorporates the hash of the record before it:

    H_i = SHA256( H_(i-1) || canonical_json(record_i) )

The very first record chains from a fixed genesis value ("0"*64). Because
each record's hash depends on all previous records, silently editing or
deleting any historical row breaks every hash computed after it — which is
what makes the chain tamper-EVIDENT rather than merely tamper-resistant.

verify_chain() walks the whole table and recomputes every hash to detect
exactly where (if anywhere) the chain was broken.
"""
import hashlib
import json
import datetime
from typing import Optional
from sqlalchemy.orm import Session

from . import models

GENESIS_HASH = "0" * 64


def _canonical_record(document_id, user_id, username, action, details, timestamp) -> str:
    return json.dumps(
        {
            "document_id": document_id,
            "user_id": user_id,
            "username": username,
            "action": action,
            "details": details,
            "timestamp": timestamp.isoformat(),
        },
        sort_keys=True,
    )


def append_log(
    db: Session,
    action: str,
    user: Optional[models.User] = None,
    document_id: Optional[int] = None,
    details: Optional[str] = None,
) -> models.AuditLog:
    last = db.query(models.AuditLog).order_by(models.AuditLog.id.desc()).first()
    prev_hash = last.record_hash if last else GENESIS_HASH

    timestamp = datetime.datetime.utcnow()
    user_id = user.id if user else None
    username = user.username if user else None

    canonical = _canonical_record(document_id, user_id, username, action, details, timestamp)
    record_hash = hashlib.sha256((prev_hash + canonical).encode("utf-8")).hexdigest()

    entry = models.AuditLog(
        document_id=document_id,
        user_id=user_id,
        username=username,
        action=action,
        details=details,
        timestamp=timestamp,
        prev_hash=prev_hash,
        record_hash=record_hash,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def verify_chain(db: Session):
    """Recomputes every hash in order and reports the first broken link, if any."""
    records = db.query(models.AuditLog).order_by(models.AuditLog.id.asc()).all()
    expected_prev = GENESIS_HASH

    for rec in records:
        if rec.prev_hash != expected_prev:
            return False, len(records), rec.id, f"prev_hash mismatch at record {rec.id}"

        canonical = _canonical_record(
            rec.document_id, rec.user_id, rec.username, rec.action, rec.details, rec.timestamp
        )
        recomputed = hashlib.sha256((rec.prev_hash + canonical).encode("utf-8")).hexdigest()

        if recomputed != rec.record_hash:
            return False, len(records), rec.id, f"record_hash mismatch at record {rec.id} (data was altered)"

        expected_prev = rec.record_hash

    return True, len(records), None, "Audit chain intact — no tampering detected."
