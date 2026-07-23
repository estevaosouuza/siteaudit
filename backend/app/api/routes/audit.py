from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query, UploadFile, File
from fastapi.responses import StreamingResponse, FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from typing import Optional
import asyncio
import json

from app.database import get_db
from app.models.audit import Audit, AuditIssue, AuditPage, AuditStatus
from app.schemas.audit import (
    AuditCreate, AuditResponse, AuditSummary,
    AuditListResponse, IssueResponse, PageResponse, AuditProgress,
    ScoresResponse,
)
from app.services.audit_runner import AuditRunner

router = APIRouter(prefix="/audits", tags=["audits"])

# Mapa de progresso em memória (em prod usar Redis)
_progress: dict[int, AuditProgress] = {}


def _build_scores(audit: Audit) -> ScoresResponse:
    return ScoresResponse(
        overall=audit.score_overall,
        seo=audit.score_seo,
        performance=audit.score_performance,
        security=audit.score_security,
        accessibility=audit.score_accessibility,
        html=audit.score_html,
        css=audit.score_css,
        javascript=audit.score_javascript,
        best_practices=audit.score_best_practices,
        infrastructure=audit.score_infrastructure,
    )


def _audit_to_summary(audit: Audit) -> AuditSummary:
    return AuditSummary(
        id=audit.id,
        url=audit.url,
        domain=audit.domain,
        status=audit.status.value,
        created_at=audit.created_at,
        completed_at=audit.completed_at,
        duration_seconds=audit.duration_seconds,
        scores=_build_scores(audit),
        total_pages=audit.total_pages,
        total_issues=audit.total_issues,
        issues_critical=audit.issues_critical,
        issues_high=audit.issues_high,
        issues_medium=audit.issues_medium,
        issues_low=audit.issues_low,
    )


@router.post("/", response_model=AuditSummary, status_code=202)
async def create_audit(
    payload: AuditCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    from app.utils.http import extract_domain, normalize_url

    url = normalize_url(payload.url)
    domain = extract_domain(url)

    audit = Audit(
        url=url,
        domain=domain,
        status=AuditStatus.pending,
        options=payload.options.model_dump(),
    )
    db.add(audit)
    await db.flush()
    await db.refresh(audit)
    audit_id = audit.id

    # Commit explicitly so the background task session can see the record
    await db.commit()

    _progress[audit_id] = AuditProgress(
        audit_id=audit_id,
        status="pending",
        current_step="Aguardando início...",
    )

    background_tasks.add_task(_run_audit_bg, audit_id, url, payload.options.model_dump())

    return _audit_to_summary(audit)


async def _run_audit_bg(audit_id: int, url: str, options: dict):
    from app.database import AsyncSessionLocal

    def progress_cb(step: str, pct: float, pages_found: int = 0, pages_crawled: int = 0):
        if audit_id in _progress:
            _progress[audit_id].current_step = step
            _progress[audit_id].progress = pct
            _progress[audit_id].pages_found = pages_found
            _progress[audit_id].pages_crawled = pages_crawled

    async with AsyncSessionLocal() as db:
        runner = AuditRunner(db, progress_callback=progress_cb)
        await runner.run(audit_id, url, options)

    if audit_id in _progress:
        _progress[audit_id].status = "completed"
        _progress[audit_id].progress = 100.0


@router.get("/", response_model=AuditListResponse)
async def list_audits(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    domain: Optional[str] = None,
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    q = select(Audit).order_by(desc(Audit.created_at))
    count_q = select(func.count()).select_from(Audit)

    if domain:
        q = q.where(Audit.domain.ilike(f"%{domain}%"))
        count_q = count_q.where(Audit.domain.ilike(f"%{domain}%"))
    if status:
        q = q.where(Audit.status == status)
        count_q = count_q.where(Audit.status == status)

    total = (await db.execute(count_q)).scalar_one()
    audits = (await db.execute(q.offset((page - 1) * per_page).limit(per_page))).scalars().all()

    return AuditListResponse(
        total=total,
        page=page,
        per_page=per_page,
        items=[_audit_to_summary(a) for a in audits],
    )


@router.get("/{audit_id}/progress", response_model=AuditProgress)
async def get_progress(audit_id: int):
    if audit_id not in _progress:
        raise HTTPException(status_code=404, detail="Audit not found or not started")
    return _progress[audit_id]


@router.get("/{audit_id}/progress/stream")
async def stream_progress(audit_id: int):
    async def event_generator():
        while True:
            if audit_id in _progress:
                p = _progress[audit_id]
                yield f"data: {json.dumps(p.model_dump())}\n\n"
                if p.progress >= 100 or p.status in ("completed", "failed"):
                    break
            await asyncio.sleep(1)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/{audit_id}", response_model=AuditResponse)
async def get_audit(audit_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Audit).where(Audit.id == audit_id))
    audit = result.scalar_one_or_none()
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")

    issues_result = await db.execute(
        select(AuditIssue).where(AuditIssue.audit_id == audit_id).order_by(
            AuditIssue.severity
        )
    )
    issues = issues_result.scalars().all()

    return AuditResponse(
        id=audit.id,
        url=audit.url,
        domain=audit.domain,
        status=audit.status.value,
        created_at=audit.created_at,
        completed_at=audit.completed_at,
        duration_seconds=audit.duration_seconds,
        scores=_build_scores(audit),
        total_pages=audit.total_pages,
        total_issues=audit.total_issues,
        issues_critical=audit.issues_critical,
        issues_high=audit.issues_high,
        issues_medium=audit.issues_medium,
        issues_low=audit.issues_low,
        options=audit.options,
        crawler_result=audit.crawler_result,
        seo_result=audit.seo_result,
        performance_result=audit.performance_result,
        security_result=audit.security_result,
        links_result=audit.links_result,
        images_result=audit.images_result,
        css_result=audit.css_result,
        js_result=audit.js_result,
        html_result=audit.html_result,
        accessibility_result=audit.accessibility_result,
        technologies_result=audit.technologies_result,
        lighthouse_result=audit.lighthouse_result,
        traffic_result=audit.traffic_result,
        uptime_result=audit.uptime_result,
        ai_summary=audit.ai_summary,
        issues=[
            IssueResponse(
                id=i.id,
                page_url=i.page_url,
                category=i.category.value,
                severity=i.severity.value,
                code=i.code,
                title=i.title,
                description=i.description,
                impact=i.impact,
                how_to_fix=i.how_to_fix,
                fix_example=i.fix_example,
                effort=i.effort,
                doc_url=i.doc_url,
                evidence=i.evidence,
                affected_count=i.affected_count,
            )
            for i in issues
        ],
    )


@router.get("/{audit_id}/pages", response_model=list[PageResponse])
async def get_audit_pages(
    audit_id: int,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(AuditPage)
        .where(AuditPage.audit_id == audit_id)
        .offset(skip)
        .limit(limit)
    )
    pages = result.scalars().all()
    return [PageResponse.model_validate(p) for p in pages]


@router.get("/{audit_id}/issues", response_model=list[IssueResponse])
async def get_audit_issues(
    audit_id: int,
    severity: Optional[str] = None,
    category: Optional[str] = None,
    skip: int = 0,
    limit: int = 200,
    db: AsyncSession = Depends(get_db),
):
    q = select(AuditIssue).where(AuditIssue.audit_id == audit_id)
    if severity:
        q = q.where(AuditIssue.severity == severity)
    if category:
        q = q.where(AuditIssue.category == category)
    result = await db.execute(q.offset(skip).limit(limit))
    issues = result.scalars().all()
    return [
        IssueResponse(
            id=i.id,
            page_url=i.page_url,
            category=i.category.value,
            severity=i.severity.value,
            code=i.code,
            title=i.title,
            description=i.description,
            impact=i.impact,
            how_to_fix=i.how_to_fix,
            fix_example=i.fix_example,
            effort=i.effort,
            doc_url=i.doc_url,
            evidence=i.evidence,
            affected_count=i.affected_count,
        )
        for i in issues
    ]


@router.delete("/{audit_id}", status_code=204)
async def delete_audit(audit_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Audit).where(Audit.id == audit_id))
    audit = result.scalar_one_or_none()
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")
    await db.delete(audit)
    _progress.pop(audit_id, None)


@router.post("/{audit_id}/uptime")
async def upload_uptime_csv(
    audit_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    from app.modules.uptime_module.parser import parse_uptime_csv

    result = await db.execute(select(Audit).where(Audit.id == audit_id))
    audit = result.scalar_one_or_none()
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")

    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Somente arquivos CSV são aceitos")

    content = await file.read()
    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Arquivo muito grande (máx. 50 MB)")

    uptime_data = parse_uptime_csv(content)
    if "error" in uptime_data:
        raise HTTPException(status_code=422, detail=uptime_data["error"])

    audit.uptime_result = uptime_data
    await db.commit()

    return uptime_data
