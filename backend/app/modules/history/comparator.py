from datetime import datetime


class AuditComparator:

    def compare(self, audit_a, audit_b) -> dict:
        """Compare two audits and return delta analysis."""
        scores_a = self._extract_scores(audit_a)
        scores_b = self._extract_scores(audit_b)

        deltas = {}
        for key in scores_a:
            a_val = scores_a[key]
            b_val = scores_b.get(key)
            if a_val is not None and b_val is not None:
                delta = round(b_val - a_val, 1)
                deltas[key] = {
                    "before": a_val,
                    "after": b_val,
                    "delta": delta,
                    "trend": "improved" if delta > 0 else ("declined" if delta < 0 else "stable"),
                    "change_pct": round(((b_val - a_val) / a_val * 100) if a_val > 0 else 0, 1),
                }

        issues_a = audit_a.total_issues or 0
        issues_b = audit_b.total_issues or 0
        pages_a = audit_a.total_pages or 0
        pages_b = audit_b.total_pages or 0

        return {
            "audit_a": {
                "id": audit_a.id,
                "url": audit_a.url,
                "date": audit_a.created_at.isoformat() if audit_a.created_at else "",
                "scores": scores_a,
            },
            "audit_b": {
                "id": audit_b.id,
                "url": audit_b.url,
                "date": audit_b.created_at.isoformat() if audit_b.created_at else "",
                "scores": scores_b,
            },
            "score_deltas": deltas,
            "issues_delta": {
                "before": issues_a,
                "after": issues_b,
                "delta": issues_b - issues_a,
                "trend": "improved" if issues_b < issues_a else ("declined" if issues_b > issues_a else "stable"),
            },
            "pages_delta": {
                "before": pages_a,
                "after": pages_b,
                "delta": pages_b - pages_a,
            },
            "overall_trend": self._overall_trend(deltas),
            "summary": self._build_summary(deltas, issues_a, issues_b),
        }

    def _extract_scores(self, audit) -> dict:
        return {
            "overall": audit.score_overall,
            "seo": audit.score_seo,
            "performance": audit.score_performance,
            "security": audit.score_security,
            "accessibility": audit.score_accessibility,
            "html": audit.score_html,
            "css": audit.score_css,
            "javascript": audit.score_javascript,
            "best_practices": audit.score_best_practices,
        }

    def _overall_trend(self, deltas: dict) -> str:
        if not deltas:
            return "stable"
        overall_delta = deltas.get("overall", {}).get("delta", 0)
        if overall_delta > 5:
            return "significantly_improved"
        elif overall_delta > 0:
            return "improved"
        elif overall_delta < -5:
            return "significantly_declined"
        elif overall_delta < 0:
            return "declined"
        return "stable"

    def _build_summary(self, deltas: dict, issues_before: int, issues_after: int) -> str:
        overall = deltas.get("overall", {})
        delta = overall.get("delta", 0)
        before = overall.get("before", 0)
        after = overall.get("after", 0)

        issues_fixed = max(0, issues_before - issues_after)
        issues_new = max(0, issues_after - issues_before)

        parts = [f"Score geral: {before} → {after} ({'+' if delta >= 0 else ''}{delta} pts)."]
        if issues_fixed:
            parts.append(f"{issues_fixed} problema(s) resolvido(s).")
        if issues_new:
            parts.append(f"{issues_new} problema(s) novo(s) encontrado(s).")
        return " ".join(parts)
