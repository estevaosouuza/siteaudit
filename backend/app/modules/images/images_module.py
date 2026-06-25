import asyncio
import re
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from app.modules.base import BaseModule, ModuleResult
from app.utils.http import build_http_client


NEXT_GEN_FORMATS = {"webp", "avif", "svg"}
LEGACY_FORMATS = {"jpg", "jpeg", "png", "gif", "bmp", "tiff"}


class ImagesModule(BaseModule):
    name = "images"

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
        images = soup.find_all("img")

        analysis = []
        missing_alt = []
        too_large_images = []
        broken_images = []
        non_lazy = []
        legacy_format = []

        semaphore = asyncio.Semaphore(10)

        async def check_image(img_tag) -> dict:
            src = img_tag.get("src") or img_tag.get("data-src") or img_tag.get("data-lazy-src", "")
            if not src or src.startswith("data:"):
                return {}

            abs_src = urljoin(url, src)
            alt = img_tag.get("alt", "")
            title = img_tag.get("title", "")
            loading = img_tag.get("loading", "")
            width = img_tag.get("width", "")
            height = img_tag.get("height", "")

            ext = abs_src.split("?")[0].rsplit(".", 1)[-1].lower()

            info = {
                "src": abs_src[:200],
                "alt": alt,
                "title": title,
                "loading": loading,
                "width": width,
                "height": height,
                "format": ext,
                "is_lazy": loading == "lazy",
                "has_alt": bool(alt),
                "has_dimensions": bool(width and height),
                "size_bytes": 0,
                "status_code": 0,
            }

            async with semaphore:
                try:
                    async with build_http_client(timeout=8, follow_redirects=True) as client:
                        resp = await client.head(abs_src)
                        info["status_code"] = resp.status_code
                        info["size_bytes"] = int(resp.headers.get("content-length", 0))
                        if info["size_bytes"] == 0:
                            r2 = await client.get(abs_src)
                            info["size_bytes"] = len(r2.content)
                            info["status_code"] = r2.status_code
                except Exception:
                    info["status_code"] = 0

            return info

        tasks = [check_image(img) for img in images[:100]]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for img_info in results:
            if not img_info or isinstance(img_info, Exception):
                continue
            analysis.append(img_info)

            if not img_info.get("has_alt"):
                missing_alt.append(img_info["src"])

            if img_info.get("status_code") in (0, 404, 410):
                broken_images.append({"src": img_info["src"], "status": img_info.get("status_code")})

            size_kb = img_info.get("size_bytes", 0) / 1024
            if size_kb > 200:
                too_large_images.append({"src": img_info["src"], "size_kb": round(size_kb)})

            if not img_info.get("is_lazy"):
                non_lazy.append(img_info["src"])

            fmt = img_info.get("format", "")
            if fmt in LEGACY_FORMATS:
                legacy_format.append(img_info["src"])

        # Issues
        if missing_alt:
            result.add_issue("IMG_MISSING_ALT",
                f"{len(missing_alt)} imagem(ns) sem atributo ALT",
                "medium", "images",
                "Imagens sem ALT perdem oportunidade de SEO e prejudicam acessibilidade.",
                "SEO: Google não interpreta imagens sem ALT. Acessibilidade: leitores de tela ignoram.",
                "Adicione alt descritivo e com keyword relevante a cada imagem.",
                '<img src="produto.jpg" alt="Camiseta azul - Marca XYZ">',
                "medium", evidence={"sample": missing_alt[:5]},
                affected_count=len(missing_alt))

        if broken_images:
            result.add_issue("IMG_BROKEN",
                f"{len(broken_images)} imagem(ns) quebrada(s)",
                "high", "images",
                "Imagens retornando 404 ou sem resposta.",
                "Experiência do usuário comprometida. SEO afetado.",
                "Corrija o caminho das imagens ou remova-as do HTML.",
                evidence={"broken": broken_images[:5]},
                affected_count=len(broken_images))

        if too_large_images:
            result.add_issue("IMG_TOO_LARGE",
                f"{len(too_large_images)} imagem(ns) acima de 200KB",
                "high", "performance",
                "Imagens pesadas aumentam tempo de carregamento.",
                "LCP afetado. Google penaliza em Core Web Vitals.",
                "Comprima imagens com ferramentas como Squoosh, TinyPNG ou converta para WebP/AVIF.",
                evidence={"heavy_images": too_large_images[:5]},
                affected_count=len(too_large_images))

        if legacy_format and len(legacy_format) > 3:
            result.add_issue("IMG_LEGACY_FORMAT",
                f"{len(legacy_format)} imagem(ns) em formato legado (JPG/PNG)",
                "medium", "performance",
                "WebP e AVIF oferecem 25-50% menos tamanho com mesma qualidade.",
                "Páginas mais lentas e maior consumo de dados móveis.",
                "Converta imagens para WebP (suporte amplo) ou AVIF (mais eficiente).",
                affected_count=len(legacy_format))

        non_lazy_below_fold = non_lazy[3:]  # primeiras 3 provavelmente above the fold
        if len(non_lazy_below_fold) > 5:
            result.add_issue("IMG_NO_LAZY_LOAD",
                f"{len(non_lazy_below_fold)} imagem(ns) sem lazy loading",
                "medium", "performance",
                "Imagens carregadas mesmo antes de serem visíveis pelo usuário.",
                "Aumenta tempo de carregamento inicial e consumo de bandwidth.",
                'Adicione loading="lazy" às imagens que não estão above the fold.',
                '<img src="imagem.jpg" loading="lazy" alt="...">',
                "low",
                "https://web.dev/browser-level-image-lazy-loading/",
                affected_count=len(non_lazy_below_fold))

        result.data = {
            "total_images": len(images),
            "analyzed": len(analysis),
            "missing_alt_count": len(missing_alt),
            "broken_count": len(broken_images),
            "too_large_count": len(too_large_images),
            "non_lazy_count": len(non_lazy),
            "legacy_format_count": len(legacy_format),
            "images": analysis[:30],
        }

        score = 100.0
        score -= min(len(missing_alt) * 3, 20)
        score -= min(len(broken_images) * 5, 25)
        score -= min(len(too_large_images) * 4, 20)
        result.score = max(0.0, min(100.0, round(score, 1)))

        return result
