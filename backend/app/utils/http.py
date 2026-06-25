import httpx
import tldextract
from urllib.parse import urlparse, urljoin, urlunparse
from typing import Optional
import validators
from app.config import settings


def normalize_url(url: str) -> str:
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    parsed = urlparse(url)
    normalized = urlunparse((
        parsed.scheme,
        parsed.netloc.lower(),
        parsed.path or "/",
        parsed.params,
        parsed.query,
        "",  # remove fragment
    ))
    return normalized


def extract_domain(url: str) -> str:
    extracted = tldextract.extract(url)
    if extracted.subdomain and extracted.subdomain != "www":
        return f"{extracted.subdomain}.{extracted.domain}.{extracted.suffix}"
    return f"{extracted.domain}.{extracted.suffix}"


def is_same_domain(url1: str, url2: str) -> bool:
    d1 = tldextract.extract(url1)
    d2 = tldextract.extract(url2)
    if d1.domain != d2.domain or d1.suffix != d2.suffix:
        return False
    # Treat empty subdomain and "www" as equivalent; reject other subdomains
    sub1 = '' if d1.subdomain in ('', 'www') else d1.subdomain
    sub2 = '' if d2.subdomain in ('', 'www') else d2.subdomain
    return sub1 == sub2


def is_valid_url(url: str) -> bool:
    return bool(validators.url(url))


def get_base_url(url: str) -> str:
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}"


def make_absolute(base: str, href: str) -> Optional[str]:
    try:
        return urljoin(base, href)
    except Exception:
        return None


def build_http_client(
    timeout: int = None,
    follow_redirects: bool = True,
    verify_ssl: bool = False,
) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=httpx.Timeout(timeout or settings.crawler_timeout),
        follow_redirects=follow_redirects,
        verify=verify_ssl,
        headers={"User-Agent": settings.crawler_user_agent},
        http2=True,
    )
