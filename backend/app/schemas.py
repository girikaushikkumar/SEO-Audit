from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class AuditCreate(BaseModel):
    url: HttpUrl


class AuditStarted(BaseModel):
    audit_id: str
    status: str = "completed"


class PageAudit(BaseModel):
    url: str
    status_code: int
    issues: list[str]
    metrics: dict[str, Any]


class AuditResult(BaseModel):
    audit_id: str
    url: str
    status: str
    summary: dict[str, int]
    pages: list[PageAudit]
    assumptions: list[str] = Field(default_factory=list)
    created_at: str
