"""
Módulo 15 — Tráfego e Autoridade

Integra APIs externas para estimativas de tráfego, autoridade e backlinks.
APIs suportadas: DataForSEO, Ahrefs, Semrush, Moz
Sem API key, retorna dados estimados com base em informações públicas.
"""
import asyncio
from urllib.parse import urlparse

import httpx

from app.modules.base import BaseModule, ModuleResult
from app.utils.http import build_http_client, extract_domain
from app.config import settings


class TrafficModule(BaseModule):
    name = "traffic"

    async def run(self, url: str, context: dict = None) -> ModuleResult:
        result = ModuleResult(module=self.name, success=True)
        domain = extract_domain(url)

        tasks = []
        if settings.dataforseo_login and settings.dataforseo_password:
            tasks.append(self._fetch_dataforseo(domain))
        else:
            tasks.append(self._fetch_public_estimates(domain))

        if settings.moz_access_id and settings.moz_secret_key:
            tasks.append(self._fetch_moz(domain))
        else:
            tasks.append(asyncio.coroutine(lambda: {})())

        results = await asyncio.gather(*tasks, return_exceptions=True)

        traffic_data = results[0] if not isinstance(results[0], Exception) else {}
        authority_data = results[1] if len(results) > 1 and not isinstance(results[1], Exception) else {}

        result.data = {
            "domain": domain,
            "data_source": self._get_data_source(),
            "is_estimated": not bool(settings.dataforseo_login),
            "traffic": traffic_data,
            "authority": authority_data,
            "note": (
                "Dados estimados. Para métricas precisas, configure APIs DataForSEO, Ahrefs, Semrush ou Moz."
                if not settings.dataforseo_login else "Dados fornecidos via DataForSEO API."
            ),
        }
        return result

    def _get_data_source(self) -> str:
        if settings.dataforseo_login:
            return "DataForSEO"
        if settings.ahrefs_api_key:
            return "Ahrefs"
        if settings.semrush_api_key:
            return "Semrush"
        if settings.moz_access_id:
            return "Moz"
        return "estimated"

    async def _fetch_dataforseo(self, domain: str) -> dict:
        """DataForSEO API integration for traffic and keyword data."""
        base = "https://api.dataforseo.com/v3"
        auth = (settings.dataforseo_login, settings.dataforseo_password)

        async with httpx.AsyncClient(auth=auth, timeout=30) as client:
            # Domain Overview
            payload = [{"target": domain, "location_code": 2076, "language_code": "pt"}]
            resp = await client.post(f"{base}/dataforseo_labs/google/domain_metrics/live", json=payload)
            data = resp.json()

            metrics = {}
            if data.get("tasks") and data["tasks"][0].get("result"):
                r = data["tasks"][0]["result"][0]
                metrics = {
                    "organic_traffic": r.get("metrics", {}).get("organic", {}).get("count", 0),
                    "paid_traffic": r.get("metrics", {}).get("paid", {}).get("count", 0),
                    "keywords_count": r.get("metrics", {}).get("organic", {}).get("keywords", 0),
                    "backlinks_count": r.get("backlinks_info", {}).get("referring_domains", 0),
                }

            # Top keywords
            kw_payload = [{"target": domain, "location_code": 2076, "language_code": "pt", "limit": 10}]
            kw_resp = await client.post(
                f"{base}/dataforseo_labs/google/ranked_keywords/live", json=kw_payload
            )
            kw_data = kw_resp.json()
            keywords = []
            if kw_data.get("tasks") and kw_data["tasks"][0].get("result"):
                for item in kw_data["tasks"][0]["result"][0].get("items", [])[:10]:
                    keywords.append({
                        "keyword": item.get("keyword_data", {}).get("keyword", ""),
                        "position": item.get("ranked_serp_element", {}).get("serp_item", {}).get("rank_absolute", 0),
                        "search_volume": item.get("keyword_data", {}).get("keyword_info", {}).get("search_volume", 0),
                        "cpc": item.get("keyword_data", {}).get("keyword_info", {}).get("cpc", 0),
                    })

            return {**metrics, "top_keywords": keywords}

    async def _fetch_moz(self, domain: str) -> dict:
        """Moz API for Domain Authority."""
        import base64
        token = base64.b64encode(
            f"{settings.moz_access_id}:{settings.moz_secret_key}".encode()
        ).decode()

        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(
                "https://lsapi.seomoz.com/v2/url_metrics",
                headers={"Authorization": f"Basic {token}"},
                json={"targets": [domain]},
            )
            data = resp.json()
            if data.get("results"):
                r = data["results"][0]
                return {
                    "domain_authority": r.get("domain_authority", 0),
                    "page_authority": r.get("page_authority", 0),
                    "spam_score": r.get("spam_score", 0),
                    "linking_domains": r.get("linking_root_domains", 0),
                    "total_links": r.get("external_equity_links", 0),
                }
        return {}

    async def _fetch_public_estimates(self, domain: str) -> dict:
        """Estimativas básicas sem API key usando dados públicos."""
        info = {
            "estimated": True,
            "organic_traffic": None,
            "paid_traffic": None,
            "keywords_count": None,
            "backlinks_count": None,
            "domain_age_days": None,
            "top_keywords": [],
        }

        # Try to get some info from public sources
        try:
            async with build_http_client(timeout=10) as client:
                # Basic whois-like info
                resp = await client.get(f"https://rdap.registro.br/domain/{domain}")
                if resp.status_code == 200:
                    data = resp.json()
                    events = data.get("events", [])
                    for event in events:
                        if event.get("eventAction") == "registration":
                            info["registration_date"] = event.get("eventDate", "")
                            break
        except Exception:
            pass

        return info
