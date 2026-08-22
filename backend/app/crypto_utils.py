"""
Cryptographic core of SecureDoc-LI.

- sha256_bytes(): produces the document's tamper-evidence fingerprint.
- encrypt_bytes()/decrypt_bytes(): AES-256-GCM authenticated encryption.
  GCM gives us confidentiality AND built-in integrity/authenticity for the
  ciphertext itself (separate from, and in addition to, the SHA-256 hash
  we keep for chain-of-custody / tamper-evidence purposes).
"""
import hashlib
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from .config import AES_MASTER_KEY

NONCE_SIZE = 12  # 96-bit nonce, standard for GCM


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encrypt_bytes(plaintext: bytes) -> bytes:
    """Returns nonce || ciphertext(+tag), ready to write to disk."""
    aesgcm = AESGCM(AES_MASTER_KEY)
    nonce = os.urandom(NONCE_SIZE)
    ciphertext = aesgcm.encrypt(nonce, plaintext, associated_data=None)
    return nonce + ciphertext


def decrypt_bytes(blob: bytes) -> bytes:
    aesgcm = AESGCM(AES_MASTER_KEY)
    nonce, ciphertext = blob[:NONCE_SIZE], blob[NONCE_SIZE:]
    return aesgcm.decrypt(nonce, ciphertext, associated_data=None)
