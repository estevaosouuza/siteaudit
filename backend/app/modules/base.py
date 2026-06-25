from abc import ABC, abstractmethod
from typing import Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class ModuleResult:
    module: str
    success: bool
    data: dict = field(default_factory=dict)
    issues: list[dict] = field(default_factory=list)
    score: Optional[float] = None
    error: Optional[str] = None
    duration_ms: float = 0.0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    def add_issue(
        self,
        code: str,
        title: str,
        severity: str,
        category: str,
        description: str = "",
        impact: str = "",
        how_to_fix: str = "",
        fix_example: str = "",
        effort: str = "medium",
        doc_url: str = "",
        evidence: Any = None,
        page_url: str = "",
        affected_count: int = 1,
    ):
        self.issues.append({
            "code": code,
            "title": title,
            "severity": severity,
            "category": category,
            "description": description,
            "impact": impact,
            "how_to_fix": how_to_fix,
            "fix_example": fix_example,
            "effort": effort,
            "doc_url": doc_url,
            "evidence": evidence,
            "page_url": page_url,
            "affected_count": affected_count,
        })

    def to_dict(self) -> dict:
        return {
            "module": self.module,
            "success": self.success,
            "data": self.data,
            "issues": self.issues,
            "score": self.score,
            "error": self.error,
            "duration_ms": self.duration_ms,
        }


class BaseModule(ABC):
    name: str = "base"

    def __init__(self, options: dict = None):
        self.options = options or {}
        self.logger = logging.getLogger(f"siteaudit.{self.name}")

    @abstractmethod
    async def run(self, url: str, context: dict = None) -> ModuleResult:
        """Execute the module analysis."""

    async def safe_run(self, url: str, context: dict = None) -> ModuleResult:
        started = datetime.utcnow()
        try:
            result = await self.run(url, context)
            result.started_at = started
            result.completed_at = datetime.utcnow()
            result.duration_ms = (result.completed_at - started).total_seconds() * 1000
            return result
        except Exception as e:
            self.logger.error(f"Module {self.name} failed for {url}: {e}", exc_info=True)
            return ModuleResult(
                module=self.name,
                success=False,
                error=str(e),
                started_at=started,
                completed_at=datetime.utcnow(),
            )
