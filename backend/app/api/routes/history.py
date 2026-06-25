from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.database import get_db
from app.models.history import AuditHistory
from app.models.audit import Audit

router = APIRouter(prefix="/history", tags=["history"])


@router.get("/{domain}")
async def get_domain_history(
    domain: str,
    limit: int = Query(default=10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(AuditHistory)
        .where(AuditHistory.domain == domain)
        .order_by(desc(AuditHistory.created_at))
        .limit(limit)
    )
    history = result.scalars().all()

    return [
        {
            "id": h.id,
            "audit_id": h.audit_id,
            "domain": h.domain,
            "created_at": h.created_at,
            "scores": {
                "overall": h.score_overall,
                "seo": h.score_seo,
                "performance": h.score_performance,
                "security": h.score_security,
                "accessibility": h.score_accessibility,
            },
            "total_pages": h.total_pages,
            "total_issues": h.total_issues,
            "issues_critical": h.issues_critical,
            "delta": h.delta,
        }
        for h in history
    ]


@router.get("/{domain}/compare")
async def compare_audits(
    domain: str,
    audit_id_a: int,
    audit_id_b: int,
    db: AsyncSession = Depends(get_db),
):
    from app.modules.history.comparator import AuditComparator

    result_a = await db.execute(select(Audit).where(Audit.id == audit_id_a))
    audit_a = result_a.scalar_one_or_none()
    result_b = await db.execute(select(Audit).where(Audit.id == audit_id_b))
    audit_b = result_b.scalar_one_or_none()

    if not audit_a or not audit_b:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Uma ou ambas auditorias não encontradas")

    comparator = AuditComparator()
    return comparator.compare(audit_a, audit_b)
