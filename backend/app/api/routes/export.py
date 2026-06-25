from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.audit import Audit, AuditIssue, AuditStatus

router = APIRouter(prefix="/export", tags=["export"])

EXPORT_FORMATS = ["pdf", "docx", "xlsx", "csv", "json", "html", "markdown"]


@router.get("/{audit_id}/{format}")
async def export_audit(
    audit_id: int,
    format: str,
    db: AsyncSession = Depends(get_db),
):
    if format not in EXPORT_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Formato inválido. Use: {', '.join(EXPORT_FORMATS)}"
        )

    result = await db.execute(
        select(Audit)
        .where(Audit.id == audit_id)
        .options(selectinload(Audit.issues))
    )
    audit = result.scalar_one_or_none()
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")
    if audit.status != AuditStatus.completed:
        raise HTTPException(status_code=400, detail="Audit ainda não concluído")

    from app.modules.export_module.exporter import AuditExporter
    exporter = AuditExporter(audit)
    content, content_type, filename = await exporter.export(format)

    return Response(
        content=content,
        media_type=content_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
