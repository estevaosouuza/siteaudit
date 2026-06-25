from sqlalchemy import String, Integer, Float, DateTime, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from typing import Optional

from app.database import Base


class AuditHistory(Base):
    __tablename__ = "audit_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    audit_id: Mapped[int] = mapped_column(Integer, ForeignKey("audits.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Snapshot de scores
    score_overall: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_seo: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_performance: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_security: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_accessibility: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    total_pages: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    total_issues: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    issues_critical: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # Dados de comparação
    delta: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
