import asyncio
import time
import re
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from app.modules.base import BaseModule, ModuleResult
from app.utils.http import build_http_client, get_base_url


class PerformanceModule(BaseModule):
    name = "performance"

    async def run(self, url: str, context: dict = None) -> ModuleResult:
        result = ModuleResult(module=self.name, success=True)

        timing, resources, optimizations = await asyncio.gather(
            self._measure_timing(url),
            self._analyze_resources(url),
            self._check_optimizations(url),
        )

        # Issues
        if timing.get("ttfb_ms", 0) > 800:
            result.add_issue("PERF_HIGH_TTFB",
                f"TTFB alto ({timing['ttfb_ms']:.0f}ms)",
                "high", "performance",
                "Time to First Byte acima de 800ms indica problema no servidor.",
                "Usuários percebem lentidão. Core Web Vital afetado.",
                "Otimize servidor, habilite cache, use CDN, reduza processamento back-end.",
                evidence={"ttfb_ms": timing.get("ttfb_ms")})

        if timing.get("load_time_ms", 0) > 3000:
            result.add_issue("PERF_SLOW_LOAD",
                f"Página lenta ({timing['load_time_ms']:.0f}ms)",
                "high", "performance",
                "Tempo total de carregamento acima de 3 segundos.",
                "Taxa de rejeição aumenta ~32% quando load time vai de 1s para 3s (Google).",
                "Comprima recursos, habilite cache, use CDN, otimize imagens.",
                evidence={"load_time_ms": timing.get("load_time_ms")})

        total_size_kb = resources.get("total_size_bytes", 0) / 1024
        if total_size_kb > 3000:
            result.add_issue("PERF_PAGE_TOO_HEAVY",
                f"Página muito pesada ({total_size_kb:.0f} KB)",
                "high", "performance",
                f"Peso total da página: {total_size_kb:.0f} KB. Recomendado: < 1500 KB.",
                "Páginas pesadas consomem dados móveis e demoram em conexões lentas.",
                "Comprima imagens, remova JS/CSS não utilizado, minimize assets.",
                evidence={"size_kb": round(total_size_kb)})

        if not optimizations.get("gzip") and not optimizations.get("brotli"):
            result.add_issue("PERF_NO_COMPRESSION",
                "Compressão de resposta não habilitada",
                "high", "performance",
                "Nem GZIP nem Brotli estão habilitados no servidor.",
                "Recursos podem ser 70-80% menores com compressão.",
                "Habilite Brotli (preferido) ou GZIP no servidor web.",
                "# Nginx\ngzip on;\ngzip_types text/plain text/css application/json application/javascript;\nbrotli on;",
                "low",
                "https://web.dev/uses-text-compression/")

        if not optimizations.get("http2"):
            result.add_issue("PERF_NO_HTTP2",
                "HTTP/2 não habilitado",
                "medium", "performance",
                "O servidor não usa HTTP/2, que permite multiplexing e reduz latência.",
                "HTTP/2 é até 2x mais rápido que HTTP/1.1 para múltiplos recursos.",
                "Habilite HTTP/2 no servidor web (requer HTTPS).",
                "listen 443 ssl http2;  # Nginx")

        js_render_blocking = resources.get("render_blocking_js", 0)
        if js_render_blocking > 0:
            result.add_issue("PERF_RENDER_BLOCKING_JS",
                f"{js_render_blocking} script(s) bloqueando renderização",
                "high", "performance",
                "Scripts sem async ou defer bloqueiam parsing do HTML.",
                "Atrasa FCP e LCP — Core Web Vitals afetados.",
                "Adicione defer ou async em scripts que não precisam rodar antes do DOM.",
                '<script src="app.js" defer></script>',
                "medium",
                "https://web.dev/render-blocking-resources/",
                affected_count=js_render_blocking)

        css_count = resources.get("css_count", 0)
        if css_count > 5:
            result.add_issue("PERF_TOO_MANY_CSS",
                f"{css_count} arquivos CSS separados",
                "medium", "performance",
                "Muitas requisições CSS aumentam latência.",
                "Cada arquivo CSS é uma requisição HTTP adicional.",
                "Concatene arquivos CSS. Use bundle em frameworks modernos.",
                affected_count=css_count)

        if not optimizations.get("cache_control"):
            result.add_issue("PERF_NO_CACHE",
                "Cache-Control não configurado",
                "medium", "performance",
                "Recursos sem Cache-Control são re-baixados em cada visita.",
                "Aumenta tempo de carregamento em visitas repetidas.",
                "Configure Cache-Control para assets estáticos: max-age=31536000",
                "Cache-Control: public, max-age=31536000, immutable")

        result.data = {
            "timing": timing,
            "resources": resources,
            "optimizations": optimizations,
        }
        result.score = self._calculate_score(timing, resources, optimizations, result.issues)
        return result

    async def _measure_timing(self, url: str) -> dict:
        timing = {}
        try:
            start = time.time()
            async with build_http_client(timeout=30, follow_redirects=True) as client:
                t0 = time.time()
                resp = await client.get(url)
                t1 = time.time()

                timing["dns_ms"] = 0
                timing["ttfb_ms"] = round((t1 - t0) * 1000, 1)
                timing["load_time_ms"] = round((t1 - start) * 1000, 1)
                timing["status_code"] = resp.status_code
                timing["content_type"] = resp.headers.get("content-type", "")
                timing["response_size_bytes"] = len(resp.content)

                # Check encoding
                ce = resp.headers.get("content-encoding", "")
                timing["encoding"] = ce
        except Exception as e:
            timing["error"] = str(e)
        return timing

    async def _analyze_resources(self, url: str) -> dict:
        resources = {
            "total_requests": 0,
            "total_size_bytes": 0,
            "css_count": 0,
            "css_size_bytes": 0,
            "js_count": 0,
            "js_size_bytes": 0,
            "image_count": 0,
            "image_size_bytes": 0,
            "font_count": 0,
            "render_blocking_js": 0,
            "render_blocking_css": 0,
            "resources": [],
        }
        try:
            async with build_http_client(timeout=20, follow_redirects=True) as client:
                resp = await client.get(url)
                if resp.status_code != 200:
                    return resources
                html = resp.text
                resources["total_size_bytes"] = len(resp.content)

            soup = BeautifulSoup(html, "lxml")
            base = get_base_url(url)

            # CSS
            for link in soup.find_all("link", rel="stylesheet"):
                href = link.get("href", "")
                if href:
                    resources["css_count"] += 1
                    media = link.get("media", "all")
                    if media in ("", "all", "screen"):
                        resources["render_blocking_css"] += 1

            # JS
            for script in soup.find_all("script", src=True):
                resources["js_count"] += 1
                is_async = script.get("async") is not None
                is_defer = script.get("defer") is not None
                if not is_async and not is_defer:
                    resources["render_blocking_js"] += 1

            # Images
            imgs = soup.find_all("img")
            resources["image_count"] = len(imgs)

            # Fonts
            for link in soup.find_all("link"):
                if link.get("as") == "font" or "font" in link.get("href", ""):
                    resources["font_count"] += 1

            resources["total_requests"] = (
                resources["css_count"] + resources["js_count"] +
                resources["image_count"] + resources["font_count"] + 1
            )

        except Exception as e:
            resources["error"] = str(e)
        return resources

    async def _check_optimizations(self, url: str) -> dict:
        opts = {
            "gzip": False, "brotli": False, "http2": False,
            "cache_control": False, "keep_alive": False,
            "preload": False, "prefetch": False, "dns_prefetch": False,
            "lazy_load": False,
        }
        try:
            async with build_http_client(timeout=15, follow_redirects=True) as client:
                resp = await client.get(url)
                headers = {k.lower(): v for k, v in resp.headers.items()}

                ce = headers.get("content-encoding", "")
                opts["gzip"] = "gzip" in ce
                opts["brotli"] = "br" in ce
                opts["http2"] = resp.http_version == "HTTP/2"
                opts["cache_control"] = bool(headers.get("cache-control"))
                opts["keep_alive"] = "keep-alive" in headers.get("connection", "").lower()

                html = resp.text
                soup = BeautifulSoup(html, "lxml")

                for link in soup.find_all("link"):
                    rel = link.get("rel", [])
                    if isinstance(rel, str):
                        rel = [rel]
                    if "preload" in rel:
                        opts["preload"] = True
                    if "prefetch" in rel:
                        opts["prefetch"] = True
                    if "dns-prefetch" in rel:
                        opts["dns_prefetch"] = True

                opts["lazy_load"] = bool(soup.find("img", loading="lazy"))

        except Exception:
            pass
        return opts

    def _calculate_score(self, timing: dict, resources: dict, optimizations: dict, issues: list) -> float:
        score = 100.0
        ttfb = timing.get("ttfb_ms", 0)
        load = timing.get("load_time_ms", 0)

        if ttfb > 1500:
            score -= 20
        elif ttfb > 800:
            score -= 10
        elif ttfb > 400:
            score -= 5

        if load > 5000:
            score -= 20
        elif load > 3000:
            score -= 10
        elif load > 1500:
            score -= 5

        if not optimizations.get("gzip") and not optimizations.get("brotli"):
            score -= 10
        if not optimizations.get("http2"):
            score -= 5
        if not optimizations.get("cache_control"):
            score -= 5

        rb = resources.get("render_blocking_js", 0)
        score -= min(rb * 3, 15)

        return max(0.0, min(100.0, round(score, 1)))
