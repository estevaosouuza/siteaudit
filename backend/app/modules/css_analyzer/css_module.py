import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from app.modules.base import BaseModule, ModuleResult
from app.utils.http import build_http_client


class CSSModule(BaseModule):
    name = "css"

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

        soup = BeautifulSoup(html, "lxml")

        # External stylesheets
        external_css = []
        for link in soup.find_all("link", rel="stylesheet"):
            href = link.get("href", "")
            if href:
                abs_href = urljoin(url, href)
                preload = link.get("as") == "style"
                media = link.get("media", "all")
                external_css.append({
                    "href": abs_href[:200],
                    "media": media,
                    "preload": preload,
                })

        # Inline styles
        inline_styles = soup.find_all("style")
        inline_content = "\n".join(s.get_text() for s in inline_styles)

        # Style attributes
        elements_with_style = len(soup.find_all(style=True))

        # Fetch and analyze CSS files
        css_details = []
        total_css_bytes = 0

        import asyncio
        semaphore = asyncio.Semaphore(5)

        async def fetch_css(css_info: dict) -> dict:
            async with semaphore:
                try:
                    async with build_http_client(timeout=10) as client:
                        resp = await client.get(css_info["href"])
                        if resp.status_code == 200:
                            content = resp.text
                            size = len(resp.content)
                            minified = self._is_minified(content)
                            return {
                                **css_info,
                                "size_bytes": size,
                                "size_kb": round(size / 1024, 1),
                                "minified": minified,
                                "lines": content.count("\n"),
                            }
                except Exception:
                    pass
                return {**css_info, "size_bytes": 0, "error": True}

        css_tasks = [fetch_css(c) for c in external_css[:20]]
        css_details = await asyncio.gather(*css_tasks)
        total_css_bytes = sum(c.get("size_bytes", 0) for c in css_details)

        not_minified = [c for c in css_details if not c.get("minified") and c.get("size_bytes", 0) > 2048]
        inline_size = len(inline_content.encode("utf-8"))

        # Issues
        if len(external_css) > 5:
            result.add_issue("CSS_TOO_MANY_FILES",
                f"{len(external_css)} arquivos CSS externos",
                "medium", "css",
                "Muitos arquivos CSS aumentam número de requisições HTTP.",
                "Cada arquivo CSS é uma requisição adicional que aumenta latência.",
                "Concatene e bundle os arquivos CSS. Use ferramentas como Webpack ou Vite.",
                affected_count=len(external_css))

        if not_minified:
            result.add_issue("CSS_NOT_MINIFIED",
                f"{len(not_minified)} arquivo(s) CSS não minificado(s)",
                "medium", "css",
                "CSS não minificado contém whitespace e comentários desnecessários.",
                "Aumenta tamanho de transferência em até 20-30%.",
                "Minifique CSS usando ferramentas como cssnano, CleanCSS ou o build process do framework.",
                evidence={"files": [c["href"] for c in not_minified[:3]]},
                affected_count=len(not_minified))

        if elements_with_style > 20:
            result.add_issue("CSS_EXCESSIVE_INLINE",
                f"{elements_with_style} elemento(s) com style inline",
                "low", "css",
                "Estilos inline dificultam manutenção e impossibilitam uso de cache.",
                "Não podem ser cacheados e violam separação de preocupações.",
                "Mova estilos inline para classes CSS em arquivo externo.",
                affected_count=elements_with_style)

        total_kb = total_css_bytes / 1024
        if total_kb > 500:
            result.add_issue("CSS_HEAVY",
                f"CSS total muito pesado ({total_kb:.0f} KB)",
                "medium", "performance",
                f"Total de CSS: {total_kb:.0f} KB. Recomendado: < 100 KB.",
                "CSS pesado aumenta tempo de renderização e bloqueia carregamento.",
                "Remova CSS não utilizado com PurgeCSS, use CSS-in-JS ou lazy loading de CSS.")

        result.data = {
            "external_css_count": len(external_css),
            "external_css_files": list(css_details),
            "total_css_size_bytes": total_css_bytes,
            "total_css_size_kb": round(total_css_bytes / 1024, 1),
            "not_minified_count": len(not_minified),
            "inline_styles_count": len(inline_styles),
            "inline_style_size_bytes": inline_size,
            "elements_with_style_attr": elements_with_style,
        }

        score = 100.0
        score -= min(max(0, len(external_css) - 3) * 5, 20)
        score -= min(len(not_minified) * 5, 20)
        score -= min(max(0, elements_with_style - 5) * 1, 10)
        result.score = max(0.0, min(100.0, round(score, 1)))

        return result

    def _is_minified(self, content: str) -> bool:
        if not content:
            return True
        lines = content.strip().splitlines()
        if len(lines) < 3:
            return True
        # If average line length is high, likely minified
        avg_len = len(content) / max(len(lines), 1)
        return avg_len > 200
