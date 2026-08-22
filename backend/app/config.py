"""
Central configuration for SecureDoc-LI.

For a hackathon prototype we generate/store secret material on local disk.
In a real deployment these MUST come from a secrets manager / KMS, never
from plain files checked into a repo.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent  # backend/
STORAGE_DIR = BASE_DIR / "storage"
DATA_DIR = BASE_DIR / "data"
DB_PATH = BASE_DIR / "securedoc.db"

STORAGE_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

SECRET_KEY_FILE = DATA_DIR / "jwt_secret.key"
AES_KEY_FILE = DATA_DIR / "aes_master.key"

def _load_or_create(path: Path, generator) -> bytes:
    if path.exists():
        return path.read_bytes()
    value = generator()
    path.write_bytes(value)
    return value

# JWT signing secret (random 32 bytes, hex-encoded on disk)
JWT_SECRET = _load_or_create(SECRET_KEY_FILE, lambda: os.urandom(32)).hex()
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = 60 * 8  # 8 hour session

# AES-256 master key used to encrypt every document at rest
AES_MASTER_KEY = _load_or_create(AES_KEY_FILE, lambda: os.urandom(32))  # 32 bytes = AES-256

DATABASE_URL = f"sqlite:///{DB_PATH}"

# Roles recognised by the system
ROLES = ["administrator", "investigator", "forensic_officer", "lawyer", "case_supervisor", "auditor"]

# Document categories the AI classifier predicts
DOCUMENT_CATEGORIES = [
    "Evidence",
    "Witness Statement",
    "Complaint",
    "Forensic Report",
    "Legal Notice",
    "Court Record",
]
