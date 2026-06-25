"""
Módulo 16 — IA para Recomendações

Usa Claude API para gerar:
- Resumo executivo da auditoria
- Priorização inteligente de correções
- Plano de ação personalizado
- Recomendações específicas por categoria
"""
import json

from app.modules.base import BaseModule, ModuleResult
from app.config import settings


class AIRecommendationsModule(BaseModule):
    name = "ai_recommendations"

    async def run(self, url: str, context: dict = None) -> ModuleResult:
        result = ModuleResult(module=self.name, success=True)

        if not settings.anthropic_api_key:
            result.data = {
                "available": False,
                "message": "Configure ANTHROPIC_API_KEY para habilitar recomendações com IA.",
            }
            return result

        audit_summary = self._build_audit_summary(url, context or {})

        try:
            import anthropic
            client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

            message = await client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=4096,
                system="""Você é um especialista sênior em SEO técnico, performance web e segurança.
Analise os resultados de auditoria de site e gere recomendações em português do Brasil.
Seja específico, prático e priorize pelo impacto real no negócio.
Responda sempre em JSON válido conforme o schema solicitado.""",
                messages=[
                    {
                        "role": "user",
                        "content": f"""Analise esta auditoria técnica e gere um relatório executivo em JSON:

URL auditada: {url}

Resultados da auditoria:
{json.dumps(audit_summary, ensure_ascii=False, indent=2)}

Retorne um JSON com exatamente esta estrutura:
{{
  "executive_summary": "Parágrafo executivo de 3-5 frases descrevendo o estado geral do site",
  "key_findings": [
    {{"finding": "Achado principal", "severity": "critical|high|medium|low", "impact": "Impacto no negócio"}}
  ],
  "top_priorities": [
    {{"priority": 1, "action": "Ação específica", "category": "categoria", "estimated_impact": "impacto estimado", "effort": "baixo|médio|alto"}}
  ],
  "recommendations_by_category": {{
    "seo": ["recomendação 1", "recomendação 2"],
    "performance": ["recomendação 1"],
    "security": ["recomendação 1"],
    "accessibility": ["recomendação 1"]
  }},
  "action_plan": {{
    "immediate": ["ação urgente 1", "ação urgente 2"],
    "short_term": ["ação de curto prazo 1"],
    "medium_term": ["ação de médio prazo 1"]
  }},
  "estimated_impact": {{
    "seo_improvement": "estimativa de melhoria em tráfego orgânico",
    "performance_improvement": "melhoria esperada de tempo de carregamento",
    "security_risk_reduction": "redução de risco de segurança"
  }},
  "overall_assessment": "avaliação geral em 1-2 frases"
}}""",
                    }
                ],
            )

            response_text = message.content[0].text
            # Extract JSON from response
            import re
            json_match = re.search(r"\{[\s\S]*\}", response_text)
            if json_match:
                ai_result = json.loads(json_match.group())
            else:
                ai_result = {"executive_summary": response_text}

            result.data = {
                "available": True,
                "model": "claude-sonnet-4-6",
                **ai_result,
            }

        except Exception as e:
            result.data = {
                "available": True,
                "error": str(e),
                "executive_summary": "Erro ao gerar recomendações com IA. Verifique a chave de API.",
            }

        return result

    def _build_audit_summary(self, url: str, context: dict) -> dict:
        scores = context.get("modules_scores", {})
        all_issues = context.get("all_issues", [])

        by_severity = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        by_category = {}
        for issue in all_issues:
            sev = issue.get("severity", "low")
            by_severity[sev] = by_severity.get(sev, 0) + 1
            cat = issue.get("category", "other")
            by_category[cat] = by_category.get(cat, 0) + 1

        return {
            "url": url,
            "overall_score": context.get("overall_score", 0),
            "scores": {k: round(v, 1) if v else None for k, v in scores.items()},
            "issues_summary": {
                "total": len(all_issues),
                "by_severity": by_severity,
                "by_category": by_category,
            },
            "top_issues": [
                {
                    "title": i.get("title", ""),
                    "severity": i.get("severity", ""),
                    "category": i.get("category", ""),
                    "impact": i.get("impact", ""),
                }
                for i in sorted(
                    all_issues,
                    key=lambda x: {"critical": 0, "high": 1, "medium": 2, "low": 3}.get(x.get("severity", "low"), 4)
                )[:15]
            ],
            "technologies": context.get("technologies", {}),
            "pages_count": context.get("pages_count", 0),
        }
