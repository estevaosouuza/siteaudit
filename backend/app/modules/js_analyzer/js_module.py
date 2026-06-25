import re
import asyncio
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from app.modules.base import BaseModule, ModuleResult
from app.utils.http import build_http_client


KNOWN_LIBRARIES = {
    "jquery": r"jquery[.-](\d[\d.]*)(\.min)?\.js",
    "react": r"react[.-](\d[\d.]*)(\.min)?\.js",
    "vue": r"vue[.-](\d[\d.]*)(\.min)?\.js",
    "angular": r"angular[.-](\d[\d.]*)(\.min)?\.js",
    "bootstrap": r"bootstrap[.-](\d[\d.]*)(\.min)?\.js",
    "lodash": r"lodash[.-](\d[\d.]*)(\.min)?\.js",
    "axios": r"axios[.-](\d[\d.]*)(\.min)?\.js",
    "moment": r"moment[.-](\d[\d.]*)(\.min)?\.js",
    "gsap": r"gsap[.-](\d[\d.]*)\.js",
    "swiper": r"swiper[.-](\d[\d.]*)\.js",
    "slick": r"slick[.-](\d[\d.]*)\.js",
}


class JSModule(BaseModule):
    name = "javascript"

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
        scripts = soup.find_all("script")

        external_scripts = []
        inline_scripts = []
        render_blocking = []
        libraries_detected = []

        for script in scripts:
            src = script.get("src", "")
            is_async = script.get("async") is not None
            is_defer = script.get("defer") is not None
            type_attr = script.get("type", "text/javascript").lower()

            if src:
                abs_src = urljoin(url, src)
                is_module = type_attr == "module"
                info = {
                    "src": abs_src[:200],
                    "async": is_async,
                    "defer": is_defer,
                    "module": is_module,
                    "render_blocking": not is_async and not is_defer and not is_module,
                }
                external_scripts.append(info)
                if info["render_blocking"]:
                    render_blocking.append(abs_src[:200])

                # Detect known libraries
                for lib, pattern in KNOWN_LIBRARIES.items():
                    if re.search(pattern, src, re.I):
                        libraries_detected.append({"library": lib, "src": abs_src[:200]})
            else:
                content = script.get_text(strip=True)
                if content and type_attr not in ("application/ld+json", "application/json"):
                    inline_scripts.append({
                        "length": len(content),
                        "preview": content[:100],
                    })

                    # Detect libraries in inline code
                    for lib in ["jQuery", "React", "Vue", "Angular"]:
                        if lib in content:
                            if not any(d["library"] == lib.lower() for d in libraries_detected):
                                libraries_detected.append({"library": lib.lower(), "src": "inline"})

        # Fetch and analyze JS files
        semaphore = asyncio.Semaphore(5)
        js_details = []

        async def fetch_js(info: dict) -> dict:
            async with semaphore:
                try:
                    async with build_http_client(timeout=10) as client:
                        resp = await client.get(info["src"])
                        if resp.status_code == 200:
                            size = len(resp.content)
                            content = resp.text[:5000]
                            return {
                                **info,
                                "size_bytes": size,
                                "size_kb": round(size / 1024, 1),
                                "minified": self._is_minified(resp.text),
                            }
                except Exception:
                    pass
                return {**info, "size_bytes": 0}

        js_tasks = [fetch_js(s) for s in external_scripts[:20]]
        js_details = await asyncio.gather(*js_tasks)

        total_js_bytes = sum(s.get("size_bytes", 0) for s in js_details)
        not_minified = [s for s in js_details if not s.get("minified") and s.get("size_bytes", 0) > 5000]

        # Issues
        if render_blocking:
            result.add_issue("JS_RENDER_BLOCKING",
                f"{len(render_blocking)} script(s) bloqueando renderização",
                "high", "javascript",
                "Scripts sem async ou defer bloqueiam parsing do HTML e renderização.",
                "FCP e LCP afetados. Core Web Vitals prejudicados.",
                "Adicione defer aos scripts que não dependem do DOM ou async para scripts independentes.",
                '<script src="app.js" defer></script>',
                "low",
                "https://web.dev/render-blocking-resources/",
                evidence={"blocking_scripts": render_blocking[:5]},
                affected_count=len(render_blocking))

        if not_minified:
            result.add_issue("JS_NOT_MINIFIED",
                f"{len(not_minified)} script(s) não minificado(s)",
                "medium", "javascript",
                "JavaScript não minificado transfere código desnecessário ao cliente.",
                "Aumenta tempo de download e parse do JavaScript.",
                "Use terser, uglify-js ou o processo de build do framework para minificar.",
                evidence={"files": [s["src"] for s in not_minified[:3]]},
                affected_count=len(not_minified))

        total_js_kb = total_js_bytes / 1024
        if total_js_kb > 1000:
            result.add_issue("JS_HEAVY",
                f"JavaScript total muito pesado ({total_js_kb:.0f} KB)",
                "high", "performance",
                f"Total de JS: {total_js_kb:.0f} KB. Recomendado: < 300 KB.",
                "JavaScript excessivo aumenta tempo de parse e execução, bloqueando a thread principal.",
                "Implemente code splitting, tree shaking e lazy loading de módulos.")

        if len(inline_scripts) > 10:
            result.add_issue("JS_EXCESSIVE_INLINE",
                f"{len(inline_scripts)} bloco(s) de JS inline",
                "low", "javascript",
                "JavaScript inline não pode ser cacheado pelo navegador.",
                "Cada visita re-executa o script sem cache.",
                "Mova código JavaScript para arquivos externos que podem ser cacheados.")

        result.data = {
            "external_scripts_count": len(external_scripts),
            "inline_scripts_count": len(inline_scripts),
            "render_blocking_count": len(render_blocking),
            "not_minified_count": len(not_minified),
            "total_js_size_bytes": total_js_bytes,
            "total_js_size_kb": round(total_js_kb, 1),
            "libraries_detected": libraries_detected,
            "scripts": list(js_details)[:20],
        }

        score = 100.0
        score -= min(len(render_blocking) * 8, 30)
        score -= min(len(not_minified) * 5, 20)
        if total_js_kb > 1000:
            score -= 20
        elif total_js_kb > 500:
            score -= 10
        result.score = max(0.0, min(100.0, round(score, 1)))

        return result

    def _is_minified(self, content: str) -> bool:
        if not content:
            return True
        lines = content.strip().splitlines()
        if len(lines) < 3:
            return True
        avg_len = len(content) / max(len(lines), 1)
        return avg_len > 500
