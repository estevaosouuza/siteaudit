from app.modules.base import BaseModule, ModuleResult


CATEGORY_WEIGHTS = {
    "seo": 0.20,
    "performance": 0.20,
    "security": 0.20,
    "accessibility": 0.10,
    "html": 0.05,
    "css": 0.05,
    "javascript": 0.05,
    "best_practices": 0.05,
    "infrastructure": 0.10,
}

GRADE_THRESHOLDS = [
    (90, "A", "Excelente"),
    (80, "B", "Bom"),
    (70, "C", "Satisfatório"),
    (60, "D", "Precisa Melhorar"),
    (0, "F", "Crítico"),
]


class ScoringModule(BaseModule):
    name = "scoring"

    async def run(self, url: str, context: dict = None) -> ModuleResult:
        result = ModuleResult(module=self.name, success=True)

        modules_scores = context.get("modules_scores", {}) if context else {}

        scores = {
            "seo": modules_scores.get("seo"),
            "performance": modules_scores.get("performance"),
            "security": modules_scores.get("security"),
            "accessibility": modules_scores.get("accessibility"),
            "html": modules_scores.get("html"),
            "css": modules_scores.get("css"),
            "javascript": modules_scores.get("javascript"),
            "best_practices": modules_scores.get("technologies"),
            "infrastructure": modules_scores.get("infrastructure"),
        }

        # Use Lighthouse scores if available (override)
        lighthouse = modules_scores.get("lighthouse", {})
        if lighthouse and isinstance(lighthouse, dict):
            if lighthouse.get("performance"):
                scores["performance"] = lighthouse["performance"]
            if lighthouse.get("seo"):
                scores["seo"] = max(scores["seo"] or 0, lighthouse["seo"])
            if lighthouse.get("accessibility"):
                scores["accessibility"] = max(scores["accessibility"] or 0, lighthouse["accessibility"])

        # Calculate weighted overall
        weighted_sum = 0.0
        weight_total = 0.0
        for category, weight in CATEGORY_WEIGHTS.items():
            score = scores.get(category)
            if score is not None:
                weighted_sum += score * weight
                weight_total += weight

        if weight_total > 0:
            overall = round(weighted_sum / weight_total, 1)
        else:
            overall = 0.0

        grade, label = self._get_grade(overall)

        result.data = {
            "overall": overall,
            "grade": grade,
            "label": label,
            "scores": scores,
            "weights": CATEGORY_WEIGHTS,
            "breakdown": [
                {
                    "category": cat,
                    "score": scores.get(cat),
                    "weight": weight,
                    "contribution": round((scores.get(cat) or 0) * weight, 1),
                    "grade": self._get_grade(scores.get(cat) or 0)[0],
                }
                for cat, weight in CATEGORY_WEIGHTS.items()
            ],
        }
        result.score = overall
        return result

    def _get_grade(self, score: float) -> tuple[str, str]:
        for threshold, grade, label in GRADE_THRESHOLDS:
            if score >= threshold:
                return grade, label
        return "F", "Crítico"
