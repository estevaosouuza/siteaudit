from sqlalchemy import String, Integer, Float, Boolean, Text, DateTime, JSON, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from typing import Optional
import enum

from app.database import Base


class AuditStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class IssueSeverity(str, enum.Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"
    info = "info"


class IssueCategory(str, enum.Enum):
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


class Audit(Base):
    __tablename__ = "audits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    url: Mapped[str] = mapped_column(String(2048), nullable=False, index=True)
    domain: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[AuditStatus] = mapped_column(
        Enum(AuditStatus), default=AuditStatus.pending, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Scores (0-100)
    score_overall: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_seo: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_performance: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_security: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_accessibility: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_html: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_css: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_javascript: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_best_practices: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_infrastructure: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Summary stats
    total_pages: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    total_issues: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    issues_critical: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    issues_high: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    issues_medium: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    issues_low: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Full results as JSON
    crawler_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    seo_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    performance_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    security_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    links_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    images_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    css_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    js_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    html_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    accessibility_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    technologies_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    lighthouse_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    traffic_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    uptime_result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    ai_summary: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Options used for this audit
    options: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    pages: Mapped[list["AuditPage"]] = relationship("AuditPage", back_populates="audit", cascade="all, delete-orphan")
    issues: Mapped[list["AuditIssue"]] = relationship("AuditIssue", back_populates="audit", cascade="all, delete-orphan")


class AuditPage(Base):
    __tablename__ = "audit_pages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    audit_id: Mapped[int] = mapped_column(Integer, ForeignKey("audits.id"), nullable=False, index=True)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    status_code: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    content_type: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    title: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    depth: Mapped[int] = mapped_column(Integer, default=0)
    load_time_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    page_size_bytes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_indexable: Mapped[bool] = mapped_column(Boolean, default=True)
    is_canonical: Mapped[bool] = mapped_column(Boolean, default=True)
    canonical_url: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    redirect_url: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    word_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    inbound_links: Mapped[int] = mapped_column(Integer, default=0)
    outbound_links: Mapped[int] = mapped_column(Integer, default=0)
    seo_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    performance_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    audit: Mapped["Audit"] = relationship("Audit", back_populates="pages")


class AuditIssue(Base):
    __tablename__ = "audit_issues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    audit_id: Mapped[int] = mapped_column(Integer, ForeignKey("audits.id"), nullable=False, index=True)
    page_url: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    category: Mapped[IssueCategory] = mapped_column(Enum(IssueCategory), nullable=False, index=True)
    severity: Mapped[IssueSeverity] = mapped_column(Enum(IssueSeverity), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    impact: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    how_to_fix: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    fix_example: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    effort: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    doc_url: Mapped[Optional[str]] = mapped_column(String(2048), nullable=True)
    evidence: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    affected_count: Mapped[int] = mapped_column(Integer, default=1)

    audit: Mapped["Audit"] = relationship("Audit", back_populates="issues")


class AuditResult(Base):
    __tablename__ = "audit_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    audit_id: Mapped[int] = mapped_column(Integer, ForeignKey("audits.id"), nullable=False, index=True, unique=True)
    full_result: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
