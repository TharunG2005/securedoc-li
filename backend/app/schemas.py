from pydantic import BaseModel
from typing import Optional, List
import datetime


class UserCreate(BaseModel):
    username: str
    password: str
    role: str


class UserOut(BaseModel):
    id: int
    username: str
    role: str

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str


class DocumentOut(BaseModel):
    id: int
    filename: str
    sha256_hash: str
    category: Optional[str]
    category_confidence: Optional[float]
    sensitive_entities: Optional[str]
    risk_score: float
    case_id: Optional[str]
    uploader_id: int
    created_at: datetime.datetime
    tampered_flag: int

    class Config:
        from_attributes = True


class AuditLogOut(BaseModel):
    id: int
    document_id: Optional[int]
    user_id: Optional[int]
    username: Optional[str]
    action: str
    details: Optional[str]
    timestamp: datetime.datetime
    prev_hash: str
    record_hash: str

    class Config:
        from_attributes = True


class VerifyResult(BaseModel):
    document_id: int
    integrity_ok: bool
    stored_hash: str
    recomputed_hash: str
    message: str


class ChainVerifyResult(BaseModel):
    chain_intact: bool
    total_records: int
    broken_at_record_id: Optional[int] = None
    message: str
