from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from .database import Base, engine
from . import models  # noqa: F401 ensures models are registered before create_all
from .routes import auth_routes, document_routes, audit_routes, dashboard_routes

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SecureDoc-LI API",
    description="AI-Enabled Secure Digital Document Management System for Legal & Investigation Documents",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this for a real deployment
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router)
app.include_router(document_routes.router)
app.include_router(audit_routes.router)
app.include_router(dashboard_routes.router)


@app.get("/health")
def health():
    return {"status": "ok"}


# Serve the frontend (built as plain static files) directly from FastAPI so
# the whole app runs from a single `uvicorn` process during the demo.
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
