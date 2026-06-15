from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .crawler import run_audit
from .database import fetch_audit, init_db, save_audit
from .schemas import AuditCreate, AuditResult, AuditStarted

app = FastAPI(
    title="Technical SEO Audit API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/")
def read_root() -> dict[str, str]:
    return {"message": "Technical SEO Audit API is running"}


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/audit", response_model=AuditStarted)
async def start_audit(payload: AuditCreate) -> AuditStarted:
    result = await run_audit(str(payload.url))
    save_audit(result)
    return AuditStarted(audit_id=result["audit_id"])


@app.get("/audit/{audit_id}", response_model=AuditResult)
def get_audit(audit_id: str) -> dict:
    result = fetch_audit(audit_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Audit not found")
    return result
