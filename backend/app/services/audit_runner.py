"""
Audit Runner — Orquestrador principal

Coordena a execução de todos os módulos em paralelo/sequencial,
persiste resultados no banco e atualiza o histórico.
"""
import asyncio
import time
from datetime import datetime
from typing import Callable, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.audit import Audit, AuditPage, AuditIssue, AuditStatus, IssueSeverity, IssueCategory
from app.models.history import AuditHistory

from app.modules.crawler.crawler import CrawlerModule
from app.modules.seo.seo_module import SEOModule
from app.modules.security.security_module import SecurityModule
from app.modules.performance.performance_module import PerformanceModule
from app.modules.links.links_module import LinksModule
from app.modules.images.images_module import ImagesModule
from app.modules.css_analyzer.css_module import CSSModule
from app.modules.js_analyzer.js_module import JSModule
from app.modules.html_validator.html_module import HTMLModule
from app.modules.accessibility.accessibility_module import AccessibilityModule
from app.modules.technologies.tech_module import TechnologiesModule
from app.modules.lighthouse.lighthouse_module import LighthouseModule
from app.modules.scoring.scorer import ScoringModule
from app.modules.recommendations.recommender import RecommendationsModule
from app.modules.traffic.traffic_module import TrafficModule
from app.modules.ai_recommendations.ai_module import AIRecommendationsModule

import logging

logger = logging.getLogger("siteaudit.runner")


class AuditRunner:
    def __init__(self, db: AsyncSession, progress_callback: Callable = None):
        self.db = db
        self.progress_callback = progress_callback or (lambda *a, **k: None)

    async def run(self, audit_id: int, url: str, options: dict):
        start_time = time.time()

        # Fetch audit record
        result = await self.db.execute(select(Audit).where(Audit.id == audit_id))
        audit = result.scalar_one_or_none()
        if not audit:
            logger.error(f"Audit {audit_id} not found")
            return

        # Mark as running
        audit.status = AuditStatus.running
        audit.started_at = datetime.utcnow()
        await self.db.commit()

        try:
            await self._run_modules(audit, url, options)
            audit.status = AuditStatus.completed
        except Exception as e:
            logger.error(f"Audit {audit_id} failed: {e}", exc_info=True)
            audit.status = AuditStatus.failed
            audit.error_message = str(e)
        finally:
            audit.completed_at = datetime.utcnow()
            audit.duration_seconds = round(time.time() - start_time, 2)
            await self.db.commit()
            logger.info(f"Audit {audit_id} finished in {audit.duration_seconds}s — status: {audit.status}")

    async def _run_modules(self, audit: Audit, url: str, options: dict):
        enabled_modules = set(options.get("modules", [
            "crawler", "performance", "seo", "security", "links",
            "images", "css", "javascript", "html", "accessibility",
            "technologies", "lighthouse", "scoring", "recommendations",
        ]))

        # ── Phase 1: Crawler (sequential — other modules depend on its output) ──
        self.progress_callback("Rastreando o site...", 5)
        crawler_result = None
        crawled_pages = []
        if "crawler" in enabled_modules:
            crawler = CrawlerModule(options, progress_callback=self.progress_callback)
            crawler_result = await crawler.safe_run(url)
            audit.crawler_result = crawler_result.data
            crawled_pages = crawler_result.data.get("pages", [])[:500]
            await self._save_pages(audit.id, crawled_pages)
            await self.db.commit()

        # ── Phase 2: Independent modules in parallel ──
        self.progress_callback("Executando análises...", 30)
        context = {
            "crawler_pages": crawled_pages,
            "pages_count": len(crawled_pages),
        }

        tasks = {}
        module_map = {
            "seo": (SEOModule, "seo_result"),
            "security": (SecurityModule, "security_result"),
            "performance": (PerformanceModule, "performance_result"),
            "links": (LinksModule, "links_result"),
            "images": (ImagesModule, "images_result"),
            "css": (CSSModule, "css_result"),
            "javascript": (JSModule, "js_result"),
            "html": (HTMLModule, "html_result"),
            "accessibility": (AccessibilityModule, "accessibility_result"),
            "technologies": (TechnologiesModule, "technologies_result"),
        }

        active_modules = {
            name: cls
            for name, (cls, _) in module_map.items()
            if name in enabled_modules
        }

        module_tasks = {
            name: cls(options).safe_run(url, context)
            for name, cls in active_modules.items()
        }

        module_results = {}
        if module_tasks:
            results = await asyncio.gather(*module_tasks.values(), return_exceptions=True)
            for name, res in zip(module_tasks.keys(), results):
                if isinstance(res, Exception):
                    logger.error(f"Module {name} raised: {res}")
                    continue
                module_results[name] = res

        # Save module results to audit
        for name, (cls, attr) in module_map.items():
            if name in module_results:
                setattr(audit, attr, module_results[name].data)

        # ── Phase 3: Lighthouse ──
        self.progress_callback("Executando Lighthouse...", 65)
        lighthouse_result = None
        if "lighthouse" in enabled_modules:
            lighthouse = LighthouseModule(options)
            lighthouse_result = await lighthouse.safe_run(url, context)
            audit.lighthouse_result = lighthouse_result.data

        # ── Phase 4: Traffic (optional) ──
        self.progress_callback("Coletando dados de tráfego...", 75)
        if options.get("check_traffic", False) and "traffic" in enabled_modules:
            traffic = TrafficModule(options)
            traffic_result = await traffic.safe_run(url, context)
            audit.traffic_result = traffic_result.data

        # ── Phase 5: Collect all issues ──
        self.progress_callback("Consolidando resultados...", 80)
        all_issues = []
        modules_scores = {}

        for name, res in module_results.items():
            if res and res.issues:
                all_issues.extend(res.issues)
            if res and res.score is not None:
                modules_scores[name] = res.score

        if crawler_result and crawler_result.issues:
            all_issues.extend(crawler_result.issues)

        if lighthouse_result and lighthouse_result.success and lighthouse_result.data.get("scores"):
            lh_scores = lighthouse_result.data["scores"]
            modules_scores["lighthouse"] = lh_scores

        # Save issues to DB
        await self._save_issues(audit.id, all_issues)

        # ── Phase 6: Scoring ──
        self.progress_callback("Calculando pontuação...", 87)
        scoring = ScoringModule(options)
        scoring_result = await scoring.safe_run(url, {"modules_scores": modules_scores})

        overall_score = scoring_result.data.get("overall", 0)
        scores = scoring_result.data.get("scores", {})

        audit.score_overall = overall_score
        audit.score_seo = scores.get("seo") or module_results.get("seo", type("", (), {"score": None})()).score
        audit.score_performance = scores.get("performance")
        audit.score_security = scores.get("security") or module_results.get("security", type("", (), {"score": None})()).score
        audit.score_accessibility = scores.get("accessibility")
        audit.score_html = scores.get("html") or (module_results.get("html").score if "html" in module_results else None)
        audit.score_css = scores.get("css") or (module_results.get("css").score if "css" in module_results else None)
        audit.score_javascript = scores.get("javascript") or (module_results.get("javascript").score if "javascript" in module_results else None)
        audit.score_best_practices = scores.get("best_practices")
        audit.score_infrastructure = scores.get("infrastructure")

        # Issue counts
        audit.total_issues = len(all_issues)
        audit.issues_critical = sum(1 for i in all_issues if i.get("severity") == "critical")
        audit.issues_high = sum(1 for i in all_issues if i.get("severity") == "high")
        audit.issues_medium = sum(1 for i in all_issues if i.get("severity") == "medium")
        audit.issues_low = sum(1 for i in all_issues if i.get("severity") == "low")
        audit.total_pages = len(crawled_pages)

        # ── Phase 7: Recommendations ──
        self.progress_callback("Gerando recomendações...", 92)
        recommender = RecommendationsModule(options)
        recs_result = await recommender.safe_run(url, {
            "all_issues": all_issues,
            "modules_scores": modules_scores,
            "overall_score": overall_score,
        })

        # ── Phase 8: AI Summary (optional) ──
        if options.get("run_ai_summary", False):
            self.progress_callback("Gerando resumo com IA...", 96)
            ai_module = AIRecommendationsModule(options)
            ai_result = await ai_module.safe_run(url, {
                "all_issues": all_issues,
                "modules_scores": modules_scores,
                "overall_score": overall_score,
                "technologies": audit.technologies_result or {},
                "pages_count": audit.total_pages,
            })
            audit.ai_summary = ai_result.data

        # ── Phase 9: Save history ──
        self.progress_callback("Finalizando...", 99)
        await self._save_history(audit)

        await self.db.commit()

    async def _save_pages(self, audit_id: int, pages: list):
        for page_data in pages[:500]:
            page = AuditPage(
                audit_id=audit_id,
                url=page_data.get("url", ""),
                status_code=page_data.get("status_code"),
                content_type=page_data.get("content_type", ""),
                title=page_data.get("title", ""),
                depth=page_data.get("depth", 0),
                load_time_ms=page_data.get("load_time_ms"),
                page_size_bytes=page_data.get("page_size_bytes"),
                is_indexable=page_data.get("is_indexable", True),
                canonical_url=page_data.get("canonical", ""),
                redirect_url=page_data.get("redirect_url", ""),
            )
            self.db.add(page)

    async def _save_issues(self, audit_id: int, issues: list):
        for issue_data in issues:
            try:
                category_val = issue_data.get("category", "best_practices")
                severity_val = issue_data.get("severity", "low")

                # Validate enums
                try:
                    category = IssueCategory(category_val)
                except ValueError:
                    category = IssueCategory.best_practices
                try:
                    severity = IssueSeverity(severity_val)
                except ValueError:
                    severity = IssueSeverity.low

                issue = AuditIssue(
                    audit_id=audit_id,
                    page_url=issue_data.get("page_url") or "",
                    category=category,
                    severity=severity,
                    code=issue_data.get("code", "UNKNOWN"),
                    title=issue_data.get("title", "")[:512],
                    description=issue_data.get("description", ""),
                    impact=issue_data.get("impact", ""),
                    how_to_fix=issue_data.get("how_to_fix", ""),
                    fix_example=issue_data.get("fix_example", ""),
                    effort=issue_data.get("effort", "medium"),
                    doc_url=issue_data.get("doc_url", ""),
                    evidence=issue_data.get("evidence"),
                    affected_count=issue_data.get("affected_count", 1),
                )
                self.db.add(issue)
            except Exception as e:
                logger.warning(f"Failed to save issue: {e} — {issue_data.get('code', '')}")

    async def _save_history(self, audit: Audit):
        try:
            # Get previous audit for delta
            prev_result = await self.db.execute(
                select(AuditHistory)
                .where(AuditHistory.domain == audit.domain)
                .order_by(AuditHistory.created_at.desc())
                .limit(1)
            )
            prev = prev_result.scalar_one_or_none()

            delta = None
            if prev:
                delta = {
                    "overall": round((audit.score_overall or 0) - (prev.score_overall or 0), 1),
                    "seo": round((audit.score_seo or 0) - (prev.score_seo or 0), 1),
                    "performance": round((audit.score_performance or 0) - (prev.score_performance or 0), 1),
                    "security": round((audit.score_security or 0) - (prev.score_security or 0), 1),
                }

            history = AuditHistory(
                domain=audit.domain,
                audit_id=audit.id,
                score_overall=audit.score_overall,
                score_seo=audit.score_seo,
                score_performance=audit.score_performance,
                score_security=audit.score_security,
                score_accessibility=audit.score_accessibility,
                total_pages=audit.total_pages,
                total_issues=audit.total_issues,
                issues_critical=audit.issues_critical,
                delta=delta,
            )
            self.db.add(history)
        except Exception as e:
            logger.warning(f"Failed to save history: {e}")
