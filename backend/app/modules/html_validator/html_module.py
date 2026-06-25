import re
from bs4 import BeautifulSoup

from app.modules.base import BaseModule, ModuleResult
from app.utils.http import build_http_client

OBSOLETE_TAGS = [
    "acronym", "applet", "basefont", "bgsound", "big", "blink",
    "center", "dir", "font", "frame", "frameset", "isindex",
    "keygen", "listing", "marquee", "menuitem", "nobr", "noframes",
    "plaintext", "rb", "rtc", "spacer", "strike", "tt", "u", "xmp",
]


class HTMLModule(BaseModule):
    name = "html"

    async def run(self, url: str, context: dict = None) -> ModuleResult:
        result = ModuleResult(module=self.name, success=True)

        try:
            async with build_http_client(timeout=20) as client:
                resp = await client.get(url)
                html = resp.text
        except Exception as e:
            result.success = False
            result.error = str(e)
            return result

        checks = {
            "doctype": False,
            "charset": False,
            "viewport": False,
            "lang": False,
            "favicon": False,
            "title": False,
            "meta_description": False,
        }

        soup = BeautifulSoup(html, "lxml")

        # DOCTYPE
        if html.strip().lower().startswith("<!doctype html"):
            checks["doctype"] = True

        # Charset
        if (soup.find("meta", attrs={"charset": True}) or
                soup.find("meta", attrs={"http-equiv": re.compile(r"content-type", re.I)})):
            checks["charset"] = True

        # Viewport
        if soup.find("meta", attrs={"name": re.compile(r"viewport", re.I)}):
            checks["viewport"] = True

        # Lang
        html_tag = soup.find("html")
        if html_tag and html_tag.get("lang"):
            checks["lang"] = True

        # Favicon
        if (soup.find("link", rel="icon") or
                soup.find("link", rel="shortcut icon") or
                soup.find("link", rel="apple-touch-icon")):
            checks["favicon"] = True

        # Title
        if soup.find("title") and soup.find("title").get_text(strip=True):
            checks["title"] = True

        # Meta description
        if soup.find("meta", attrs={"name": re.compile(r"description", re.I)}):
            checks["meta_description"] = True

        # Obsolete tags
        found_obsolete = {}
        for tag_name in OBSOLETE_TAGS:
            found = soup.find_all(tag_name)
            if found:
                found_obsolete[tag_name] = len(found)

        # Duplicate meta
        title_tags = soup.find_all("title")
        canonical_tags = soup.find_all("link", rel="canonical")

        # Nested tables
        tables = soup.find_all("table")
        nested_tables = sum(1 for t in tables if t.find("table"))

        # Empty links
        empty_links = [a for a in soup.find_all("a") if not a.get_text(strip=True) and not a.find("img")]

        # Missing alt on images (summary for HTML module)
        imgs_no_alt = [img for img in soup.find_all("img") if not img.get("alt")]

        # Issues
        if not checks["doctype"]:
            result.add_issue("HTML_NO_DOCTYPE", "DOCTYPE HTML5 ausente", "high", "html",
                "Sem DOCTYPE, navegadores entram em 'quirks mode' causando renderização imprevisível.",
                "Layout quebrado em alguns navegadores. SEO prejudicado.",
                "Adicione <!DOCTYPE html> como primeira linha do HTML.",
                "<!DOCTYPE html>", "low",
                "https://developer.mozilla.org/en-US/docs/Glossary/Doctype")

        if not checks["charset"]:
            result.add_issue("HTML_NO_CHARSET", "Charset não declarado", "high", "html",
                "Sem charset declarado, caracteres especiais podem ser exibidos incorretamente.",
                "Texto com acentos, símbolos e emojis pode aparecer corrompido.",
                "Adicione <meta charset='UTF-8'> dentro do <head>.",
                '<meta charset="UTF-8">', "low")

        if not checks["viewport"]:
            result.add_issue("HTML_NO_VIEWPORT", "Meta viewport ausente", "high", "html",
                "Sem viewport, a página não é responsiva em dispositivos móveis.",
                "Google penaliza páginas não otimizadas para mobile.",
                "Adicione a meta viewport padrão.",
                '<meta name="viewport" content="width=device-width, initial-scale=1">', "low",
                "https://web.dev/responsive-web-design-basics/")

        if not checks["lang"]:
            result.add_issue("HTML_NO_LANG", "Atributo lang ausente", "medium", "html",
                "Sem lang no HTML, navegadores e leitores de tela não sabem o idioma.",
                "Acessibilidade e SEO regional prejudicados.",
                'Adicione lang="pt-BR" ao elemento <html>.',
                '<html lang="pt-BR">')

        if not checks["favicon"]:
            result.add_issue("HTML_NO_FAVICON", "Favicon não encontrado", "low", "html",
                "Sem favicon, a aba do navegador mostra ícone padrão.",
                "Impacta percepção de profissionalismo da marca.",
                "Adicione um favicon e declare-o no head.",
                '<link rel="icon" href="/favicon.ico" type="image/x-icon">')

        if found_obsolete:
            result.add_issue("HTML_OBSOLETE_TAGS",
                f"{sum(found_obsolete.values())} tag(s) HTML obsoleta(s)",
                "medium", "html",
                f"Tags obsoletas encontradas: {', '.join(found_obsolete.keys())}",
                "Tags obsoletas podem ter comportamento inesperado e prejudicam acessibilidade.",
                "Substitua por equivalentes HTML5 modernos.",
                evidence={"obsolete_tags": found_obsolete})

        if len(title_tags) > 1:
            result.add_issue("HTML_DUPLICATE_TITLE", f"{len(title_tags)} tags <title> encontradas", "high", "html",
                "Múltiplas tags title causam comportamento imprevisível nos buscadores.",
                "Google pode ignorar ou escolher aleatoriamente qual title usar.",
                "Mantenha apenas uma tag <title> por página.")

        if len(canonical_tags) > 1:
            result.add_issue("HTML_DUPLICATE_CANONICAL", f"{len(canonical_tags)} tags canonical encontradas", "high", "seo",
                "Múltiplos canonicals contradizem entre si.",
                "Google ignora canonicals conflitantes.",
                "Mantenha apenas um link canonical por página.",
                affected_count=len(canonical_tags))

        if empty_links:
            result.add_issue("HTML_EMPTY_LINKS",
                f"{len(empty_links)} link(s) sem texto/imagem",
                "medium", "accessibility",
                "Links vazios não têm descrição para leitores de tela.",
                "Acessibilidade comprometida. Também pode prejudicar SEO.",
                "Adicione texto descritivo ou aria-label a todos os links.",
                affected_count=len(empty_links))

        result.data = {
            "checks": checks,
            "obsolete_tags": found_obsolete,
            "duplicate_titles": len(title_tags),
            "duplicate_canonicals": len(canonical_tags),
            "empty_links": len(empty_links),
            "nested_tables": nested_tables,
            "images_no_alt": len(imgs_no_alt),
        }

        score = 100.0
        for key, present in checks.items():
            if not present:
                score -= 10 if key in ("doctype", "charset", "viewport") else 5
        score -= min(sum(found_obsolete.values()) * 2, 10)
        result.score = max(0.0, min(100.0, round(score, 1)))

        return result
