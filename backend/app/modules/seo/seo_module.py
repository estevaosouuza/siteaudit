import re
import json
from typing import Optional
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.modules.base import BaseModule, ModuleResult
from app.utils.http import build_http_client, get_base_url, normalize_url


SCHEMA_TYPES = [
    "Organization", "LocalBusiness", "Product", "Offer", "FAQPage",
    "Event", "BreadcrumbList", "Review", "AggregateRating", "Article",
    "BlogPosting", "NewsArticle", "Person", "WebSite", "WebPage",
    "ItemList", "Recipe", "HowTo", "VideoObject", "ImageObject",
]


class SEOModule(BaseModule):
    name = "seo"

    async def run(self, url: str, context: dict = None) -> ModuleResult:
        result = ModuleResult(module=self.name, success=True)
        pages_data = context.get("crawler_pages", []) if context else []

        # Use crawled pages or fetch homepage
        if not pages_data:
            pages_data = [{"url": url}]

        homepage_url = url
        homepage_html = await self._fetch_html(homepage_url)

        homepage_analysis = self._analyze_page(homepage_url, homepage_html)

        # Check sitemap
        sitemap_info = await self._check_sitemap(get_base_url(url))

        # Check robots.txt
        robots_info = await self._check_robots(get_base_url(url))

        # Aggregate across pages (use crawled page data if available)
        page_analyses = [homepage_analysis]
        if context and context.get("pages_html"):
            for page_url, html in list(context["pages_html"].items())[:50]:
                if page_url != homepage_url:
                    page_analyses.append(self._analyze_page(page_url, html))

        # Collect all issues
        issues_summary = self._aggregate_issues(page_analyses, result)

        result.data = {
            "homepage": homepage_analysis,
            "sitemap": sitemap_info,
            "robots": robots_info,
            "pages_analyzed": len(page_analyses),
            "issues_summary": issues_summary,
        }

        # Score
        result.score = self._calculate_score(homepage_analysis, sitemap_info, robots_info, result.issues)

        return result

    def _analyze_page(self, url: str, html: str) -> dict:
        if not html:
            return {"url": url, "error": "Sem conteúdo HTML"}

        soup = BeautifulSoup(html, "lxml")
        analysis = {"url": url}

        # --- Title ---
        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else ""
        title_len = len(title)
        analysis["title"] = {
            "value": title,
            "length": title_len,
            "missing": not bool(title),
            "too_short": title_len < 30,
            "too_long": title_len > 60,
            "optimal": 30 <= title_len <= 60,
        }

        # --- Description ---
        desc_tag = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
        desc = desc_tag.get("content", "").strip() if desc_tag else ""
        desc_len = len(desc)
        analysis["description"] = {
            "value": desc,
            "length": desc_len,
            "missing": not bool(desc),
            "too_short": desc_len < 70,
            "too_long": desc_len > 160,
            "optimal": 70 <= desc_len <= 160,
        }

        # --- Canonical ---
        canonical = soup.find("link", rel="canonical")
        canonical_url = canonical.get("href", "").strip() if canonical else ""
        analysis["canonical"] = {
            "present": bool(canonical_url),
            "url": canonical_url,
            "self_referencing": canonical_url == url or canonical_url == normalize_url(url),
        }

        # --- Robots meta ---
        robots_meta = soup.find("meta", attrs={"name": re.compile(r"^robots$", re.I)})
        robots_content = robots_meta.get("content", "").lower() if robots_meta else ""
        analysis["robots_meta"] = {
            "present": bool(robots_meta),
            "content": robots_content,
            "noindex": "noindex" in robots_content,
            "nofollow": "nofollow" in robots_content,
        }

        # --- Lang ---
        html_tag = soup.find("html")
        lang = html_tag.get("lang", "") if html_tag else ""
        analysis["language"] = {"value": lang, "missing": not bool(lang)}

        # --- Viewport ---
        viewport = soup.find("meta", attrs={"name": re.compile(r"^viewport$", re.I)})
        analysis["viewport"] = {"present": bool(viewport)}

        # --- Charset ---
        charset = (
            soup.find("meta", attrs={"charset": True}) or
            soup.find("meta", attrs={"http-equiv": re.compile(r"^content-type$", re.I)})
        )
        analysis["charset"] = {"present": bool(charset)}

        # --- Headings ---
        headings = {}
        for level in range(1, 7):
            tags = soup.find_all(f"h{level}")
            headings[f"h{level}"] = {
                "count": len(tags),
                "texts": [t.get_text(strip=True)[:100] for t in tags[:5]],
            }

        h1_count = headings["h1"]["count"]
        analysis["headings"] = {
            **headings,
            "h1_missing": h1_count == 0,
            "h1_multiple": h1_count > 1,
            "h1_optimal": h1_count == 1,
        }

        # --- Open Graph ---
        og_tags = {}
        for og in soup.find_all("meta", property=re.compile(r"^og:", re.I)):
            prop = og.get("property", "").lower()
            og_tags[prop] = og.get("content", "")
        analysis["open_graph"] = {
            "present": bool(og_tags),
            "tags": og_tags,
            "og_title": og_tags.get("og:title", ""),
            "og_description": og_tags.get("og:description", ""),
            "og_image": og_tags.get("og:image", ""),
            "og_url": og_tags.get("og:url", ""),
        }

        # --- Twitter Card ---
        twitter_tags = {}
        for tw in soup.find_all("meta", attrs={"name": re.compile(r"^twitter:", re.I)}):
            name = tw.get("name", "").lower()
            twitter_tags[name] = tw.get("content", "")
        analysis["twitter_card"] = {
            "present": bool(twitter_tags),
            "tags": twitter_tags,
        }

        # --- Content ---
        body = soup.find("body")
        text = body.get_text(separator=" ", strip=True) if body else ""
        words = text.split()
        word_count = len(words)
        analysis["content"] = {
            "word_count": word_count,
            "reading_time_minutes": round(word_count / 200),
            "thin_content": word_count < 300,
            "has_lorem_ipsum": "lorem ipsum" in text.lower(),
        }

        # --- URL analysis ---
        parsed = urlparse(url)
        path = parsed.path
        analysis["url_analysis"] = {
            "path": path,
            "length": len(url),
            "too_long": len(url) > 100,
            "has_special_chars": bool(re.search(r"[^a-zA-Z0-9\-_./]", path)),
            "has_underscores": "_" in path,
            "has_params": bool(parsed.query),
            "depth": path.count("/") - 1 if path.startswith("/") else 0,
        }

        # --- Schema.org ---
        schemas = []
        for script in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(script.string or "")
                schemas.append(data)
            except Exception:
                pass
        schema_types_found = []
        for schema in schemas:
            t = schema.get("@type", "")
            if isinstance(t, list):
                schema_types_found.extend(t)
            elif t:
                schema_types_found.append(t)
        analysis["schema_org"] = {
            "present": bool(schemas),
            "types": schema_types_found,
            "schemas": schemas[:5],
        }

        # --- Images ALT ---
        images = soup.find_all("img")
        imgs_without_alt = [
            img.get("src", "")[:100]
            for img in images
            if not img.get("alt")
        ]
        analysis["images"] = {
            "total": len(images),
            "without_alt": len(imgs_without_alt),
            "sample_missing_alt": imgs_without_alt[:5],
        }

        return analysis

    def _aggregate_issues(self, analyses: list[dict], result: ModuleResult) -> dict:
        issues = {
            "title_missing": 0,
            "title_too_short": 0,
            "title_too_long": 0,
            "desc_missing": 0,
            "desc_too_short": 0,
            "desc_too_long": 0,
            "h1_missing": 0,
            "h1_multiple": 0,
            "canonical_missing": 0,
            "noindex_pages": 0,
            "thin_content": 0,
            "no_og": 0,
            "no_schema": 0,
            "lang_missing": 0,
            "imgs_no_alt": 0,
        }

        for a in analyses:
            page_url = a.get("url", "")
            if a.get("error"):
                continue

            # Title checks
            t = a.get("title", {})
            if t.get("missing"):
                issues["title_missing"] += 1
                result.add_issue("SEO_TITLE_MISSING", "Tag <title> ausente", "high", "seo",
                    "A tag title é essencial para SEO e aparece nos resultados de busca.",
                    "Reduz drasticamente o ranqueamento no Google.",
                    "Adicione uma tag <title> única e descritiva entre 30-60 caracteres.",
                    '<title>Minha Página - Empresa</title>', "low",
                    "https://developers.google.com/search/docs/appearance/title-link",
                    page_url=page_url)
            elif t.get("too_long"):
                issues["title_too_long"] += 1
                result.add_issue("SEO_TITLE_TOO_LONG", f"Title muito longo ({t['length']} chars)", "medium", "seo",
                    f"Title com {t['length']} caracteres. Google trunca após ~60.",
                    "Title truncado perde impacto no resultado de busca.",
                    "Reduza o title para 30-60 caracteres mantendo a keyword principal no início.",
                    page_url=page_url, evidence={"title": t.get("value", "")[:80]})
            elif t.get("too_short"):
                issues["title_too_short"] += 1

            # Description checks
            d = a.get("description", {})
            if d.get("missing"):
                issues["desc_missing"] += 1
                result.add_issue("SEO_DESC_MISSING", "Meta description ausente", "high", "seo",
                    "A meta description aumenta o CTR nos resultados de busca.",
                    "Google pode gerar uma descrição própria, geralmente menos atrativa.",
                    "Adicione uma meta description única de 70-160 caracteres com CTA.",
                    '<meta name="description" content="Descrição clara e atrativa da página.">', "low",
                    "https://developers.google.com/search/docs/appearance/snippet",
                    page_url=page_url)
            elif d.get("too_long"):
                issues["desc_too_long"] += 1

            # H1 checks
            h = a.get("headings", {})
            if h.get("h1_missing"):
                issues["h1_missing"] += 1
                result.add_issue("SEO_H1_MISSING", "Tag H1 ausente", "high", "seo",
                    "H1 é o título principal da página. Essencial para SEO on-page.",
                    "Sinaliza ao Google sobre o tema principal da página.",
                    "Adicione exatamente um H1 por página com a keyword principal.",
                    page_url=page_url)
            elif h.get("h1_multiple"):
                issues["h1_multiple"] += 1
                result.add_issue("SEO_H1_MULTIPLE", f"Múltiplos H1 ({h['h1']['count']})", "medium", "seo",
                    "Mais de um H1 confunde os motores de busca sobre o tema principal.",
                    "Dilui a relevância da keyword principal.",
                    "Mantenha apenas um H1 por página. Demais títulos usem H2-H6.",
                    page_url=page_url, evidence={"h1_texts": h.get("h1", {}).get("texts", [])})

            # Canonical
            c = a.get("canonical", {})
            if not c.get("present"):
                issues["canonical_missing"] += 1

            # Robots noindex
            if a.get("robots_meta", {}).get("noindex"):
                issues["noindex_pages"] += 1

            # Thin content
            if a.get("content", {}).get("thin_content"):
                issues["thin_content"] += 1

            # Open Graph
            if not a.get("open_graph", {}).get("present"):
                issues["no_og"] += 1

            # Schema
            if not a.get("schema_org", {}).get("present"):
                issues["no_schema"] += 1

            # Lang
            if a.get("language", {}).get("missing"):
                issues["lang_missing"] += 1

            # Images ALT
            img_data = a.get("images", {})
            issues["imgs_no_alt"] += img_data.get("without_alt", 0)

        # Add aggregate issues
        if issues["no_og"] > 0:
            result.add_issue("SEO_NO_OG_TAGS", "Open Graph ausente", "medium", "seo",
                "Tags Open Graph controlam como o site aparece ao ser compartilhado no Facebook, LinkedIn.",
                "Compartilhamentos sociais sem OG ficam sem imagem e título atrativo.",
                "Adicione og:title, og:description, og:image e og:url em todas as páginas.",
                '<meta property="og:title" content="Título">\n<meta property="og:description" content="Descrição">',
                "medium", "https://ogp.me/", affected_count=issues["no_og"])

        if issues["lang_missing"] > 0:
            result.add_issue("SEO_LANG_MISSING", "Atributo lang ausente no <html>", "medium", "seo",
                "O atributo lang indica o idioma da página para buscadores e leitores de tela.",
                "Pode afetar ranqueamento em buscas regionais e acessibilidade.",
                'Adicione lang="pt-BR" ou lang="en" ao elemento <html>.',
                '<html lang="pt-BR">', "low",
                "https://www.w3.org/International/questions/qa-html-language-declarations",
                affected_count=issues["lang_missing"])

        if issues["imgs_no_alt"] > 0:
            result.add_issue("SEO_IMAGES_NO_ALT", f"{issues['imgs_no_alt']} imagem(ns) sem ALT", "medium", "seo",
                "Imagens sem ALT perdem oportunidade de ranqueamento no Google Imagens.",
                "Também prejudica acessibilidade para usuários de leitores de tela.",
                "Adicione texto ALT descritivo e com keywords relevantes a todas as imagens.",
                '<img src="produto.jpg" alt="Camiseta azul manga curta - Marca XYZ">',
                "medium", affected_count=issues["imgs_no_alt"])

        return issues

    async def _check_sitemap(self, base_url: str) -> dict:
        candidates = [
            f"{base_url}/sitemap.xml",
            f"{base_url}/sitemap_index.xml",
        ]
        result = {"found": False, "url": "", "pages_count": 0, "errors": []}

        async with build_http_client(timeout=15) as client:
            for sitemap_url in candidates:
                try:
                    resp = await client.get(sitemap_url)
                    if resp.status_code == 200:
                        result["found"] = True
                        result["url"] = sitemap_url
                        soup = BeautifulSoup(resp.text, "xml")
                        locs = soup.find_all("loc")
                        result["pages_count"] = len(locs)
                        break
                except Exception as e:
                    result["errors"].append(str(e))

        return result

    async def _check_robots(self, base_url: str) -> dict:
        info = {"found": False, "content": "", "errors": [], "blocks_googlebot": False}
        try:
            async with build_http_client(timeout=10) as client:
                resp = await client.get(f"{base_url}/robots.txt")
                if resp.status_code == 200:
                    info["found"] = True
                    info["content"] = resp.text[:2000]
                    info["blocks_googlebot"] = bool(
                        re.search(r"User-agent:\s*Googlebot[\s\S]*?Disallow:\s*/", resp.text, re.I)
                    )
        except Exception as e:
            info["errors"].append(str(e))
        return info

    async def _fetch_html(self, url: str) -> str:
        try:
            async with build_http_client(timeout=20) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    return resp.text
        except Exception:
            pass
        return ""

    def _calculate_score(
        self, homepage: dict, sitemap: dict, robots: dict, issues: list
    ) -> float:
        score = 100.0
        penalties = {
            "critical": 15, "high": 8, "medium": 4, "low": 1,
        }
        for issue in issues:
            severity = issue.get("severity", "low")
            score -= penalties.get(severity, 1)
        return max(0.0, min(100.0, round(score, 1)))
