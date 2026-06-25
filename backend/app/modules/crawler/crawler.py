import asyncio
import re
import time
from collections import defaultdict
from urllib.parse import urlparse, urljoin, urlunparse
from typing import Callable, Optional
from dataclasses import dataclass, field

import httpx
from bs4 import BeautifulSoup

from app.modules.base import BaseModule, ModuleResult
from app.utils.http import (
    normalize_url, is_same_domain, get_base_url,
    extract_domain, build_http_client,
)
from app.config import settings


@dataclass
class PageData:
    url: str
    status_code: int = 0
    content_type: str = ""
    title: str = ""
    depth: int = 0
    load_time_ms: float = 0.0
    page_size_bytes: int = 0
    redirect_url: str = ""
    links: list[str] = field(default_factory=list)
    external_links: list[str] = field(default_factory=list)
    is_indexable: bool = True
    noindex: bool = False
    nofollow: bool = False
    canonical: str = ""
    error: str = ""
    html: str = ""


class CrawlerModule(BaseModule):
    name = "crawler"

    def __init__(self, options: dict = None, progress_callback: Callable = None):
        super().__init__(options)
        self.progress_callback = progress_callback
        self.max_pages = options.get("max_pages", settings.crawler_max_pages) if options else settings.crawler_max_pages
        self.max_depth = options.get("max_depth", settings.crawler_max_depth) if options else settings.crawler_max_depth
        self.concurrency = options.get("concurrency", settings.crawler_concurrency) if options else settings.crawler_concurrency
        self.respect_robots = options.get("respect_robots", settings.crawler_respect_robots) if options else settings.crawler_respect_robots
        self.render_js = options.get("render_javascript", True) if options else True

    async def run(self, url: str, context: dict = None) -> ModuleResult:
        result = ModuleResult(module=self.name, success=True)
        base_url = get_base_url(url)
        domain = extract_domain(url)

        disallowed = await self._fetch_robots(base_url) if self.respect_robots else set()
        sitemap_urls = await self._discover_sitemaps(base_url)

        visited: dict[str, PageData] = {}
        queue: asyncio.Queue = asyncio.Queue()
        await queue.put((url, 0))
        in_queue: set[str] = {normalize_url(url)}
        failed_urls: list[str] = []
        redirect_chains: list[dict] = []
        path_counts: dict[str, int] = {}  # count query-string variants per path

        semaphore = asyncio.Semaphore(self.concurrency)

        async def crawl_one(page_url: str, depth: int) -> Optional[PageData]:
            async with semaphore:
                return await self._fetch_page(page_url, depth, base_url)

        while not queue.empty() and len(visited) < self.max_pages:
            batch = []
            while not queue.empty() and len(batch) < self.concurrency:
                try:
                    item = queue.get_nowait()
                    batch.append(item)
                except asyncio.QueueEmpty:
                    break

            tasks = [crawl_one(u, d) for u, d in batch]
            pages = await asyncio.gather(*tasks, return_exceptions=True)

            for (page_url, depth), page in zip(batch, pages):
                if isinstance(page, Exception) or page is None:
                    failed_urls.append(page_url)
                    continue

                visited[page_url] = page

                if page.redirect_url:
                    redirect_chains.append({
                        "from": page_url,
                        "to": page.redirect_url,
                        "status": page.status_code,
                    })

                if depth < self.max_depth and page.status_code == 200:
                    for link in page.links:
                        norm = normalize_url(link)
                        if norm not in in_queue and norm not in visited:
                            if is_same_domain(norm, url):
                                if norm not in disallowed:
                                    # Limit query-string variants per path to 3
                                    parsed_link = urlparse(norm)
                                    path_key = f"{parsed_link.netloc}{parsed_link.path}"
                                    if parsed_link.query:
                                        if path_counts.get(path_key, 0) >= 3:
                                            continue
                                        path_counts[path_key] = path_counts.get(path_key, 0) + 1
                                    await queue.put((norm, depth + 1))
                                    in_queue.add(norm)

                if self.progress_callback:
                    self.progress_callback(
                        f"Rastreando: {page_url[:60]}...",
                        min(len(visited) / self.max_pages * 100, 99),
                        pages_found=len(in_queue),
                        pages_crawled=len(visited),
                    )

        # Build site tree
        pages_list = []
        broken_urls = []
        all_external = set()

        for url_key, page in visited.items():
            pages_list.append({
                "url": page.url,
                "status_code": page.status_code,
                "title": page.title,
                "depth": page.depth,
                "load_time_ms": page.load_time_ms,
                "page_size_bytes": page.page_size_bytes,
                "redirect_url": page.redirect_url,
                "is_indexable": page.is_indexable,
                "noindex": page.noindex,
                "nofollow": page.nofollow,
                "canonical": page.canonical,
                "content_type": page.content_type,
                "links_count": len(page.links),
                "external_links_count": len(page.external_links),
            })
            if page.status_code in (404, 410, 500, 503, 0):
                broken_urls.append({"url": page.url, "status": page.status_code})
            all_external.update(page.external_links)

        # Issues
        if broken_urls:
            result.add_issue(
                code="BROKEN_PAGES",
                title=f"{len(broken_urls)} página(s) com erro",
                severity="high",
                category="links",
                description="Páginas retornando códigos de erro HTTP.",
                impact="Prejudica SEO e experiência do usuário.",
                how_to_fix="Corrija ou remova as páginas com erro. Configure redirecionamentos adequados.",
                evidence={"broken_urls": broken_urls[:20]},
                affected_count=len(broken_urls),
            )

        orphan_pages = self._find_orphans(visited)
        if orphan_pages:
            result.add_issue(
                code="ORPHAN_PAGES",
                title=f"{len(orphan_pages)} página(s) órfã(s) detectada(s)",
                severity="medium",
                category="seo",
                description="Páginas sem links internos apontando para elas.",
                impact="Páginas órfãs não são indexadas eficientemente.",
                how_to_fix="Adicione links internos para estas páginas na navegação ou em conteúdo relevante.",
                evidence={"orphan_urls": orphan_pages[:10]},
                affected_count=len(orphan_pages),
            )

        result.data = {
            "total_pages": len(visited),
            "pages_crawled": len(visited),
            "pages_failed": len(failed_urls),
            "broken_urls_count": len(broken_urls),
            "external_links_count": len(all_external),
            "redirect_chains_count": len(redirect_chains),
            "orphan_pages_count": len(orphan_pages),
            "sitemap_urls_found": len(sitemap_urls),
            "disallowed_paths_count": len(disallowed),
            "pages": pages_list,
            "broken_urls": broken_urls,
            "failed_urls": failed_urls[:50],
            "redirect_chains": redirect_chains[:50],
            "sitemap_urls": list(sitemap_urls)[:10],
            "external_links_sample": list(all_external)[:30],
        }

        return result

    async def _fetch_page(self, url: str, depth: int, base_url: str) -> Optional[PageData]:
        page = PageData(url=url, depth=depth)
        start = time.time()

        try:
            async with build_http_client(timeout=20, follow_redirects=False) as client:
                resp = await client.get(url)
                page.status_code = resp.status_code
                page.load_time_ms = (time.time() - start) * 1000
                page.content_type = resp.headers.get("content-type", "")

                if resp.status_code in (301, 302, 303, 307, 308):
                    location = resp.headers.get("location", "")
                    page.redirect_url = urljoin(url, location)
                    return page

                if resp.status_code != 200:
                    return page

                body = resp.content
                page.page_size_bytes = len(body)

                if "text/html" not in page.content_type:
                    return page

                html = body.decode(resp.encoding or "utf-8", errors="replace")
                page.html = html
                soup = BeautifulSoup(html, "lxml")

                # Title
                title_tag = soup.find("title")
                page.title = title_tag.get_text(strip=True) if title_tag else ""

                # Robots meta
                robots_meta = soup.find("meta", attrs={"name": re.compile(r"^robots$", re.I)})
                if robots_meta:
                    content = robots_meta.get("content", "").lower()
                    page.noindex = "noindex" in content
                    page.nofollow = "nofollow" in content
                    page.is_indexable = not page.noindex

                # Canonical
                canonical = soup.find("link", rel="canonical")
                page.canonical = canonical.get("href", "") if canonical else ""

                # Extract links
                for a in soup.find_all("a", href=True):
                    href = a["href"].strip()
                    if href.startswith(("#", "mailto:", "tel:", "javascript:")):
                        continue
                    abs_url = urljoin(url, href)
                    abs_url = abs_url.split("#")[0]
                    if is_same_domain(abs_url, base_url):
                        page.links.append(abs_url)
                    elif abs_url.startswith("http"):
                        page.external_links.append(abs_url)

        except Exception as e:
            page.error = str(e)
            page.status_code = 0

        return page

    async def _fetch_robots(self, base_url: str) -> set[str]:
        disallowed = set()
        try:
            async with build_http_client(timeout=10) as client:
                resp = await client.get(f"{base_url}/robots.txt")
                if resp.status_code == 200:
                    for line in resp.text.splitlines():
                        line = line.strip()
                        if line.lower().startswith("disallow:"):
                            path = line[9:].strip()
                            if path:
                                disallowed.add(base_url + path)
        except Exception:
            pass
        return disallowed

    async def _discover_sitemaps(self, base_url: str) -> set[str]:
        sitemaps = set()
        candidates = [
            f"{base_url}/sitemap.xml",
            f"{base_url}/sitemap_index.xml",
            f"{base_url}/sitemap.xml.gz",
            f"{base_url}/sitemap/",
        ]
        async with build_http_client(timeout=10) as client:
            for url in candidates:
                try:
                    resp = await client.get(url)
                    if resp.status_code == 200:
                        sitemaps.add(url)
                except Exception:
                    pass
        return sitemaps

    def _find_orphans(self, visited: dict[str, PageData]) -> list[str]:
        all_urls = set(visited.keys())
        linked = set()
        for page in visited.values():
            for link in page.links:
                linked.add(normalize_url(link))
        orphans = all_urls - linked
        # Remove homepage from orphan check
        return [u for u in orphans if urlparse(u).path not in ("", "/")]
