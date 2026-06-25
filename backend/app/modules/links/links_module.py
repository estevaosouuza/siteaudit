import asyncio
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from app.modules.base import BaseModule, ModuleResult
from app.utils.http import build_http_client, is_same_domain, normalize_url


class LinksModule(BaseModule):
    name = "links"

    async def run(self, url: str, context: dict = None) -> ModuleResult:
        result = ModuleResult(module=self.name, success=True)

        crawler_pages = context.get("crawler_pages", []) if context else []
        all_links = set()

        # Collect all links from crawled pages
        for page in crawler_pages[:100]:
            page_url = page.get("url", "")
            try:
                async with build_http_client(timeout=15) as client:
                    resp = await client.get(page_url)
                    if resp.status_code == 200 and "text/html" in resp.headers.get("content-type", ""):
                        soup = BeautifulSoup(resp.text, "lxml")
                        for a in soup.find_all("a", href=True):
                            href = a["href"].strip()
                            if href.startswith(("#", "mailto:", "tel:", "javascript:")):
                                continue
                            abs_url = urljoin(page_url, href).split("#")[0]
                            if abs_url.startswith("http"):
                                all_links.add(abs_url)
            except Exception:
                continue

        if not all_links:
            # Fallback: just check homepage
            try:
                async with build_http_client(timeout=15) as client:
                    resp = await client.get(url)
                    soup = BeautifulSoup(resp.text, "lxml")
                    for a in soup.find_all("a", href=True):
                        href = a["href"].strip()
                        if href.startswith(("#", "mailto:", "tel:", "javascript:")):
                            continue
                        abs_url = urljoin(url, href).split("#")[0]
                        if abs_url.startswith("http"):
                            all_links.add(abs_url)
            except Exception:
                pass

        internal_links = [l for l in all_links if is_same_domain(l, url)]
        external_links = [l for l in all_links if not is_same_domain(l, url)]

        # Check broken links (sample)
        semaphore = asyncio.Semaphore(10)
        broken = []
        redirect_chains = []

        async def check_link(link_url: str):
            async with semaphore:
                try:
                    async with build_http_client(timeout=10, follow_redirects=False) as client:
                        resp = await client.get(link_url)
                        status = resp.status_code
                        if status in (404, 410, 500, 503):
                            broken.append({"url": link_url, "status": status})
                        elif status in (301, 302, 307, 308):
                            location = resp.headers.get("location", "")
                            redirect_chains.append({
                                "from": link_url,
                                "to": location,
                                "status": status,
                            })
                except Exception:
                    broken.append({"url": link_url, "status": 0, "error": "timeout/connection"})

        sample = list(all_links)[:200]
        await asyncio.gather(*[check_link(l) for l in sample])

        # Issues
        if broken:
            result.add_issue("LINKS_BROKEN",
                f"{len(broken)} link(s) quebrado(s) encontrado(s)",
                "high", "links",
                "Links apontando para páginas que retornam erro 404, 410 ou 5xx.",
                "Prejudica UX e passa link equity para páginas inexistentes.",
                "Corrija ou remova links quebrados. Configure redirecionamentos 301 quando necessário.",
                evidence={"broken_links": broken[:10]},
                affected_count=len(broken))

        long_chains = [r for r in redirect_chains if True]  # could filter by chain length
        if len(redirect_chains) > 10:
            result.add_issue("LINKS_REDIRECT_CHAINS",
                f"{len(redirect_chains)} redirecionamento(s) detectado(s)",
                "medium", "links",
                "Redirecionamentos adicionam latência e diluem link equity.",
                "Cada redirecionamento adiciona tempo de carregamento.",
                "Atualize links para apontar diretamente ao destino final.",
                evidence={"sample": redirect_chains[:5]},
                affected_count=len(redirect_chains))

        result.data = {
            "total_links": len(all_links),
            "internal_links_count": len(internal_links),
            "external_links_count": len(external_links),
            "broken_links_count": len(broken),
            "redirect_count": len(redirect_chains),
            "broken_links": broken[:20],
            "redirect_chains": redirect_chains[:20],
            "external_links_sample": external_links[:20],
        }

        score = 100.0
        score -= min(len(broken) * 3, 30)
        score -= min(len(redirect_chains) * 1, 10)
        result.score = max(0.0, min(100.0, round(score, 1)))

        return result
