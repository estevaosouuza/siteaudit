import re
from bs4 import BeautifulSoup

from app.modules.base import BaseModule, ModuleResult
from app.utils.http import build_http_client


TECH_SIGNATURES = {
    "cms": {
        "WordPress": [
            r"/wp-content/", r"/wp-includes/", r"wp-json", r"WordPress",
        ],
        "Drupal": [r"Drupal", r"/sites/default/files/", r"drupal.org"],
        "Joomla": [r"/components/com_", r"Joomla!", r"/media/jui/"],
        "Shopify": [r"cdn.shopify.com", r"Shopify.theme", r"myshopify.com"],
        "VTEX": [r"vtex.com", r"vtexcommerce", r"vtex.local"],
        "Magento": [r"Magento", r"/pub/static/", r"mage/cookies"],
        "Ghost": [r"content.ghost.io", r"ghost-url"],
        "Wix": [r"wix.com", r"wixstatic.com", r"X-Wix-"],
        "Squarespace": [r"squarespace.com", r"squarespace-cdn"],
        "Webflow": [r"webflow.com", r"webflow.io"],
        "LGPD": [],
    },
    "frameworks": {
        "Next.js": [r"__NEXT_DATA__", r"_next/static"],
        "Nuxt.js": [r"__NUXT__", r"_nuxt/"],
        "Gatsby": [r"___gatsby", r"gatsby-chunk"],
        "React": [r"react-root", r"__reactFiber", r'data-reactroot'],
        "Vue.js": [r"__vue__", r"data-v-"],
        "Angular": [r"ng-version", r"_nghost-", r"angular"],
        "Svelte": [r"__svelte", r"svelte-"],
        "Laravel": [r"laravel_session", r"X-Powered-By.*Laravel"],
        "Django": [r"csrfmiddlewaretoken", r"django"],
        "Rails": [r"csrf-token.*authenticity", r"rails"],
    },
    "analytics": {
        "Google Analytics 4": [r"gtag\(", r"G-[A-Z0-9]+", r"googletagmanager.com"],
        "Google Analytics UA": [r"UA-\d+-\d+", r"ga\('create'"],
        "Google Tag Manager": [r"googletagmanager.com/gtm.js", r"GTM-[A-Z0-9]+"],
        "Facebook Pixel": [r"fbq\(", r"connect.facebook.net/.*fbevents"],
        "Hotjar": [r"hotjar.com", r"_hjSettings"],
        "Clarity": [r"clarity.ms", r"clarity\("],
        "Plausible": [r"plausible.io"],
        "Matomo": [r"_paq", r"matomo"],
        "HubSpot": [r"hubspot.com", r"hs-scripts"],
        "Intercom": [r"intercomcdn.com", r"Intercom\("],
        "Crisp": [r"crisp.chat", r"CRISP_WEBSITE_ID"],
    },
    "cdn": {
        "Cloudflare": [r"__cfRequestDuration", r"CF-Cache-Status", r"cloudflare"],
        "Fastly": [r"X-Served-By.*cache", r"fastly.net"],
        "AWS CloudFront": [r"cloudfront.net", r"X-Amz-Cf-"],
        "Akamai": [r"akamai.net", r"X-Check-Cacheable"],
        "Imperva": [r"incapsula.com", r"visid_incap"],
    },
    "fonts": {
        "Google Fonts": [r"fonts.googleapis.com", r"fonts.gstatic.com"],
        "Adobe Fonts": [r"use.typekit.net", r"typekit.com"],
        "Font Awesome": [r"fontawesome.com", r"fa-"],
    },
    "server": {
        "Nginx": [r"Server:\s*nginx"],
        "Apache": [r"Server:\s*Apache"],
        "LiteSpeed": [r"Server:\s*LiteSpeed"],
        "IIS": [r"Server:\s*Microsoft-IIS"],
        "Cloudflare": [r"Server:\s*cloudflare"],
    },
}


class TechnologiesModule(BaseModule):
    name = "technologies"

    async def run(self, url: str, context: dict = None) -> ModuleResult:
        result = ModuleResult(module=self.name, success=True)

        try:
            async with build_http_client(timeout=20) as client:
                resp = await client.get(url)
                html = resp.text
                headers_str = "\n".join(f"{k}: {v}" for k, v in resp.headers.items())
        except Exception as e:
            result.success = False
            result.error = str(e)
            return result

        soup = BeautifulSoup(html, "lxml")
        source = html + "\n" + headers_str

        detected = {}
        for category, techs in TECH_SIGNATURES.items():
            detected[category] = []
            for tech_name, patterns in techs.items():
                if any(re.search(p, source, re.I) for p in patterns):
                    detected[category].append(tech_name)

        # CMS detection from meta generator
        generator = soup.find("meta", attrs={"name": re.compile(r"generator", re.I)})
        if generator and generator.get("content"):
            gen_content = generator.get("content", "")
            if gen_content and gen_content not in detected.get("cms", []):
                detected.setdefault("cms", []).append(f"Generator: {gen_content}")

        # Language detection
        lang = "php" if "x-powered-by" in headers_str.lower() and "php" in headers_str.lower() else ""

        # Framework from HTML
        html_tag = soup.find("html")
        lang_attr = html_tag.get("lang", "") if html_tag else ""

        result.data = {
            "cms": detected.get("cms", []),
            "frameworks": detected.get("frameworks", []),
            "analytics": detected.get("analytics", []),
            "cdn": detected.get("cdn", []),
            "fonts": detected.get("fonts", []),
            "server": detected.get("server", []),
            "language": lang_attr,
            "generator": generator.get("content", "") if generator else "",
            "all_detected": {k: v for k, v in detected.items() if v},
        }

        # Issues
        analytics = detected.get("analytics", [])
        if not analytics:
            result.add_issue("TECH_NO_ANALYTICS",
                "Nenhuma ferramenta de analytics detectada",
                "medium", "best_practices",
                "Sem analytics, é impossível medir tráfego, comportamento e conversões.",
                "Impossibilidade de tomar decisões baseadas em dados.",
                "Implemente Google Analytics 4 ou outra ferramenta de análise.")

        ga_ua = any("UA-" in t for t in analytics)
        if ga_ua:
            result.add_issue("TECH_DEPRECATED_GA_UA",
                "Google Analytics Universal (UA) detectado",
                "high", "best_practices",
                "O Google Analytics Universal foi descontinuado em julho de 2024.",
                "Dados não estão sendo coletados corretamente.",
                "Migre para Google Analytics 4 (GA4) imediatamente.",
                doc_url="https://support.google.com/analytics/answer/11583528")

        result.score = 80.0  # Technologies module is informational
        return result
