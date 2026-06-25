from app.modules.base import BaseModule, ModuleResult

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
EFFORT_SCORE = {"low": 3, "medium": 2, "high": 1}
IMPACT_MAP = {
    "seo": "SEO",
    "performance": "Performance",
    "security": "Segurança",
    "accessibility": "Acessibilidade",
    "html": "Qualidade HTML",
    "css": "CSS",
    "javascript": "JavaScript",
    "links": "Links",
    "images": "Imagens",
    "infrastructure": "Infraestrutura",
    "best_practices": "Boas Práticas",
}


class RecommendationsModule(BaseModule):
    name = "recommendations"

    async def run(self, url: str, context: dict = None) -> ModuleResult:
        result = ModuleResult(module=self.name, success=True)

        all_issues = context.get("all_issues", []) if context else []
        modules_scores = context.get("modules_scores", {}) if context else {}
        overall_score = context.get("overall_score", 0) if context else 0

        # Sort and prioritize
        prioritized = sorted(
            all_issues,
            key=lambda i: (
                SEVERITY_ORDER.get(i.get("severity", "low"), 4),
                -EFFORT_SCORE.get(i.get("effort", "medium"), 2),
            )
        )

        # Build action plan
        action_plan = []
        critical = [i for i in prioritized if i.get("severity") == "critical"]
        high = [i for i in prioritized if i.get("severity") == "high"]
        medium = [i for i in prioritized if i.get("severity") == "medium"]
        low = [i for i in prioritized if i.get("severity") == "low"]

        # Quick wins: high impact + low effort
        quick_wins = [
            i for i in prioritized
            if i.get("effort") == "low" and i.get("severity") in ("high", "medium")
        ][:5]

        # Top 10 priority issues
        top_issues = prioritized[:10]

        # Category breakdown
        by_category = {}
        for issue in all_issues:
            cat = issue.get("category", "other")
            if cat not in by_category:
                by_category[cat] = {"critical": 0, "high": 0, "medium": 0, "low": 0, "total": 0}
            by_category[cat][issue.get("severity", "low")] += 1
            by_category[cat]["total"] += 1

        result.data = {
            "total_issues": len(all_issues),
            "by_severity": {
                "critical": len(critical),
                "high": len(high),
                "medium": len(medium),
                "low": len(low),
            },
            "by_category": by_category,
            "top_issues": top_issues[:10],
            "quick_wins": quick_wins,
            "action_plan": self._build_action_plan(critical, high, medium),
            "overall_score": overall_score,
        }

        return result

    def _build_action_plan(
        self, critical: list, high: list, medium: list
    ) -> list[dict]:
        plan = []

        if critical:
            plan.append({
                "phase": 1,
                "name": "Ação Imediata — Problemas Críticos",
                "description": "Corrija imediatamente. Esses problemas comprometem segurança ou funcionamento básico do site.",
                "issues": [{"title": i["title"], "code": i["code"], "category": i["category"]} for i in critical[:5]],
                "estimated_effort": "1-3 dias",
            })

        if high:
            plan.append({
                "phase": 2,
                "name": "Prioridade Alta — Esta Semana",
                "description": "Problemas com impacto significativo em SEO, performance ou segurança.",
                "issues": [{"title": i["title"], "code": i["code"], "category": i["category"]} for i in high[:8]],
                "estimated_effort": "3-7 dias",
            })

        if medium:
            plan.append({
                "phase": 3,
                "name": "Melhorias — Próximas 2-4 Semanas",
                "description": "Otimizações que melhoram a pontuação geral e experiência do usuário.",
                "issues": [{"title": i["title"], "code": i["code"], "category": i["category"]} for i in medium[:10]],
                "estimated_effort": "2-4 semanas",
            })

        return plan
