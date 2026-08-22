import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Float, Text
from sqlalchemy.orm import relationship
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False)  # see config.ROLES
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    documents = relationship("Document", back_populates="uploader")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    stored_path = Column(String, nullable=False)       # path to encrypted blob on disk
    sha256_hash = Column(String, nullable=False)        # hash of ORIGINAL plaintext at upload time
    category = Column(String, nullable=True)            # AI-predicted category
    category_confidence = Column(Float, nullable=True)
    sensitive_entities = Column(Text, nullable=True)    # JSON string of detected entities
    risk_score = Column(Float, default=0.0)
    uploader_id = Column(Integer, ForeignKey("users.id"))
    case_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    tampered_flag = Column(Integer, default=0)  # set to 1 if last verification failed

    uploader = relationship("User", back_populates="documents")


class AuditLog(Base):
    """
    Append-only, hash-chained audit trail.
    record_hash = SHA256(prev_hash + canonical_json(this_record's fields))
    Tampering with any historical row breaks every hash after it, which is
    exactly what makes this a tamper-EVIDENT (not just tamper-resistant) log.
    """
    __tablename__ = "audit_log"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    username = Column(String, nullable=True)
    action = Column(String, nullable=False)
    details = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    prev_hash = Column(String, nullable=False)
    record_hash = Column(String, nullable=False)
