from pydantic import BaseModel, HttpUrl, Field, field_validator
from typing import Optional, Any
from datetime import datetime
from enum import Enum


class IssueSeverity(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"
    info = "info"


class IssueCategory(str, Enum):
    seo = "seo"
    performance = "performance"
    security = "security"
    accessibility = "accessibility"
    html = "html"
    css = "css"
    javascript = "javascript"
    links = "links"
    images = "images"
    infrastructure = "infrastructure"
    best_practices = "best_practices"


class AuditOptions(BaseModel):
    max_pages: int = Field(default=500, ge=1, le=5000)
    max_depth: int = Field(default=10, ge=1, le=50)
    respect_robots: bool = True
    render_javascript: bool = True
    run_lighthouse: bool = True
    run_ai_summary: bool = False
    check_traffic: bool = False
    modules: list[str] = Field(
        default=[
            "crawler", "performance", "seo", "security", "links",
            "images", "css", "javascript", "html", "accessibility",
            "technologies", "lighthouse", "scoring", "recommendations",
        ]
    )


class AuditCreate(BaseModel):
    url: str = Field(..., description="URL do site a auditar")
    options: AuditOptions = Field(default_factory=AuditOptions)

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        v = v.strip()
        if not v.startswith(("http://", "https://")):
            v = "https://" + v
        return v


class ScoresResponse(BaseModel):
    overall: Optional[float] = None
    seo: Optional[float] = None
    performance: Optional[float] = None
    security: Optional[float] = None
    accessibility: Optional[float] = None
    html: Optional[float] = None
    css: Optional[float] = None
    javascript: Optional[float] = None
    best_practices: Optional[float] = None
    infrastructure: Optional[float] = None


class IssueResponse(BaseModel):
    id: int
    page_url: Optional[str] = None
    category: str
    severity: str
    code: str
    title: str
    description: Optional[str] = None
    impact: Optional[str] = None
    how_to_fix: Optional[str] = None
    fix_example: Optional[str] = None
    effort: Optional[str] = None
    doc_url: Optional[str] = None
    evidence: Optional[Any] = None
    affected_count: int = 1

    class Config:
        from_attributes = True


class PageResponse(BaseModel):
    id: int
    url: str
    status_code: Optional[int] = None
    title: Optional[str] = None
    depth: int = 0
    load_time_ms: Optional[float] = None
    page_size_bytes: Optional[int] = None
    is_indexable: bool = True
    word_count: Optional[int] = None
    inbound_links: int = 0
    outbound_links: int = 0

    class Config:
        from_attributes = True


class AuditSummary(BaseModel):
    id: int
    url: str
    domain: str
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    scores: ScoresResponse
    total_pages: Optional[int] = None
    total_issues: Optional[int] = None
    issues_critical: Optional[int] = None
    issues_high: Optional[int] = None
    issues_medium: Optional[int] = None
    issues_low: Optional[int] = None

    class Config:
        from_attributes = True


class AuditResponse(AuditSummary):
    options: Optional[Any] = None
    crawler_result: Optional[Any] = None
    seo_result: Optional[Any] = None
    performance_result: Optional[Any] = None
    security_result: Optional[Any] = None
    links_result: Optional[Any] = None
    images_result: Optional[Any] = None
    css_result: Optional[Any] = None
    js_result: Optional[Any] = None
    html_result: Optional[Any] = None
    accessibility_result: Optional[Any] = None
    technologies_result: Optional[Any] = None
    lighthouse_result: Optional[Any] = None
    traffic_result: Optional[Any] = None
    uptime_result: Optional[Any] = None
    ai_summary: Optional[Any] = None
    issues: list[IssueResponse] = []

    class Config:
        from_attributes = True


class AuditListResponse(BaseModel):
    total: int
    page: int
    per_page: int
    items: list[AuditSummary]


class AuditProgress(BaseModel):
    audit_id: int
    status: str
    progress: float = 0.0
    current_step: str = ""
    pages_found: int = 0
    pages_crawled: int = 0
    message: str = ""
