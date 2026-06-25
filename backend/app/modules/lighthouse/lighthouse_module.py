import asyncio
import json
import shutil
import tempfile
import os

from app.modules.base import BaseModule, ModuleResult
from app.config import settings


class LighthouseModule(BaseModule):
    name = "lighthouse"

    async def run(self, url: str, context: dict = None) -> ModuleResult:
        result = ModuleResult(module=self.name, success=True)

        lighthouse_available = shutil.which(settings.lighthouse_path)
        if not lighthouse_available:
            result.success = False
            result.error = "Lighthouse CLI não encontrado. Instale: npm install -g lighthouse"
            result.data = {"available": False}
            return result

        try:
            with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
                output_path = f.name

            cmd = [
                settings.lighthouse_path,
                url,
                "--output=json",
                f"--output-path={output_path}",
                "--chrome-flags=--headless --no-sandbox --disable-dev-shm-usage",
                "--quiet",
                "--only-categories=performance,accessibility,best-practices,seo,pwa",
            ]

            if settings.chrome_path:
                cmd.append(f"--chrome-path={settings.chrome_path}")

            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)

            if proc.returncode != 0:
                result.success = False
                result.error = f"Lighthouse falhou: {stderr.decode()[:500]}"
                return result

            with open(output_path, "r", encoding="utf-8") as f:
                lh_data = json.load(f)

            os.unlink(output_path)

            categories = lh_data.get("categories", {})
            scores = {
                "performance": round((categories.get("performance", {}).get("score", 0) or 0) * 100, 1),
                "accessibility": round((categories.get("accessibility", {}).get("score", 0) or 0) * 100, 1),
                "best_practices": round((categories.get("best-practices", {}).get("score", 0) or 0) * 100, 1),
                "seo": round((categories.get("seo", {}).get("score", 0) or 0) * 100, 1),
                "pwa": round((categories.get("pwa", {}).get("score", 0) or 0) * 100, 1),
            }

            # Core Web Vitals from audits
            audits = lh_data.get("audits", {})
            cwv = {
                "fcp_ms": self._get_audit_value(audits, "first-contentful-paint"),
                "lcp_ms": self._get_audit_value(audits, "largest-contentful-paint"),
                "tbt_ms": self._get_audit_value(audits, "total-blocking-time"),
                "cls": self._get_audit_value(audits, "cumulative-layout-shift"),
                "speed_index": self._get_audit_value(audits, "speed-index"),
                "tti_ms": self._get_audit_value(audits, "interactive"),
            }

            # Failed audits
            failed_audits = []
            for audit_id, audit in audits.items():
                if audit.get("score") is not None and audit.get("score", 1) < 0.9:
                    failed_audits.append({
                        "id": audit_id,
                        "title": audit.get("title", ""),
                        "description": audit.get("description", "")[:200],
                        "score": audit.get("score"),
                    })

            result.data = {
                "available": True,
                "scores": scores,
                "core_web_vitals": cwv,
                "failed_audits_count": len(failed_audits),
                "failed_audits": failed_audits[:20],
                "fetch_time": lh_data.get("fetchTime", ""),
            }
            result.score = scores.get("performance", 0)

        except asyncio.TimeoutError:
            result.success = False
            result.error = "Lighthouse timeout (120s)"
        except Exception as e:
            result.success = False
            result.error = str(e)

        return result

    def _get_audit_value(self, audits: dict, key: str) -> float:
        audit = audits.get(key, {})
        numeric = audit.get("numericValue")
        if numeric is not None:
            return round(numeric, 1)
        display = audit.get("displayValue", "")
        try:
            return float("".join(c for c in display if c.isdigit() or c == "."))
        except Exception:
            return 0.0
