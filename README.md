# SecureDoc-LI

AI-Enabled Secure Digital Document Management System for Legal and Investigation Documents — hackathon MVP.

Implements: authentication + RBAC, AES-256-GCM encryption at rest, SHA-256 document
hashing, AI-based document classification (TF-IDF + Logistic Regression), sensitive
information (PII) detection, a hash-chained tamper-evident audit log / chain-of-custody
ledger, a prototype AI risk-scoring engine, and a working dashboard.

## 1. Requirements

- Python 3.10+
- VS Code (recommended: install the "Python" extension)

## 2. Setup (run in a VS Code terminal)

```bash
cd securedoc-li/backend

# 1. Create and activate a virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Train the AI document classifier (one-time step, creates data/classifier.joblib)
python -m app.ai.train_classifier

# 4. Run the server
uvicorn app.main:app --reload --port 8000
```

Open **http://localhost:8000** — the frontend is served directly by FastAPI.

Interactive API docs (Swagger UI) are available at **http://localhost:8000/docs**.

## 3. First run walkthrough

1. Go to the **Register** tab, create an account (e.g. username `investigator1`,
   role `investigator`). Create a second account with role `administrator` for
   the demo (e.g. `admin1`) — the audit chain and tamper-simulation features
   require this role.
2. Log in.
3. **Upload Document** — pick any `.txt` or `.pdf` file (try one with a name, email,
   and phone number in it to see sensitive-entity detection fire) and upload it.
   Watch the hash, AI category, and risk score appear immediately.
4. **Documents** tab — see the file listed, download it (this re-verifies the hash
   automatically), or click **Verify**.
5. Log in as the `administrator` account and click **Simulate Tamper** on a document,
   then **Verify** it again (or try to download it) — you'll see the tamper
   detection trigger and get logged.
6. **Audit & Chain-of-Custody** tab (administrator/auditor only) — see every action
   ever taken, each cryptographically chained to the one before it, and click
   **Verify Full Audit Chain Integrity** to prove the whole ledger is untampered.
7. **Dashboard** — overview stats and document categories.

## 4. Project structure

```
securedoc-li/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entrypoint
│   │   ├── config.py            # keys, DB path, roles, categories
│   │   ├── database.py          # SQLAlchemy engine/session
│   │   ├── models.py            # User, Document, AuditLog tables
│   │   ├── schemas.py           # Pydantic request/response models
│   │   ├── auth.py              # JWT auth + RBAC dependency
│   │   ├── crypto_utils.py      # AES-256-GCM + SHA-256
│   │   ├── audit.py             # hash-chained audit log core logic
│   │   ├── risk.py              # AI-assisted risk scoring formula
│   │   ├── text_extract.py      # pull text out of txt/pdf for AI modules
│   │   ├── ai/
│   │   │   ├── train_classifier.py  # trains TF-IDF + LogisticRegression
│   │   │   ├── classify.py          # loads model, predicts category
│   │   │   └── sensitive_detect.py  # regex-based PII/entity detection
│   │   └── routes/
│   │       ├── auth_routes.py
│   │       ├── document_routes.py
│   │       ├── audit_routes.py
│   │       └── dashboard_routes.py
│   ├── storage/                 # encrypted document blobs land here
│   ├── data/                    # generated keys + trained model (gitignored)
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
└── README.md
```

## 5. How each requirement from the project brief is implemented

| Brief requirement | Implementation |
|---|---|
| Secure authentication | JWT bearer tokens + bcrypt password hashing (`auth.py`) |
| Fine-grained access control | Role field per user + `require_roles()` dependency; auditors are read-only, tamper-simulation is admin-only |
| Document hashing | `crypto_utils.sha256_bytes()` computed at upload and re-verified on every access |
| Encryption | AES-256-GCM via the `cryptography` library (`crypto_utils.py`) |
| AI document classification | TF-IDF + Logistic Regression (`ai/train_classifier.py`, `ai/classify.py`) |
| Sensitive information detection | Regex-based entity extraction for emails/phones/IDs/names (`ai/sensitive_detect.py`) |
| Chain-of-custody | Every action writes an `AuditLog` row tied to a document + user + timestamp |
| Tamper-evident audit log | Hash-chained log: `H_i = SHA256(H_(i-1) + record_i)` (`audit.py`), with a full-chain verifier |
| Document integrity verification | Hash recomputed and compared on every download/verify call |
| AI-assisted risk monitoring | `risk.py` implements the `R = w1*A + w2*S + w3*C + w4*B` formula from the brief with configurable thresholds |
| Dashboard | `/dashboard/stats` endpoint + frontend dashboard view |

## 6. Known simplifications (be upfront about these in your pitch)

- SQLite instead of PostgreSQL (swap `DATABASE_URL` in `config.py` for a Postgres URL — SQLAlchemy makes this a one-line change).
- Regex-based entity detection instead of a full NLP/transformer NER pipeline (swap-in point documented in `sensitive_detect.py`).
- No real MFA (JWT session only) or real KMS (a local key file stands in for a key-management service).
- No digital-signature (RSA/ECDSA) module yet — AES-GCM's built-in authentication tag currently provides ciphertext-tamper detection; document *signing* by a specific user is a natural "next phase" feature to mention.
- `.txt` and `.pdf` text extraction only; other formats upload/encrypt/hash correctly but are classified as "Uncategorized" since no text is extracted for them.

## 7. Resetting the demo

To wipe all data and start fresh:

```bash
# from backend/
rm securedoc.db
rm storage/*.enc
```
(Keep `data/*.key` and `data/classifier.joblib` — no need to regenerate those.)
