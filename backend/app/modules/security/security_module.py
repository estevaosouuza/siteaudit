import ssl
import socket
import re
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse

import httpx

from app.modules.base import BaseModule, ModuleResult
from app.utils.http import build_http_client, get_base_url


SECURITY_HEADERS = {
    "strict-transport-security": {
        "name": "HSTS",
        "severity": "high",
        "description": "HTTP Strict Transport Security força conexões HTTPS.",
        "doc": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Strict-Transport-Security",
        "example": "Strict-Transport-Security: max-age=31536000; includeSubDomains; preload",
    },
    "content-security-policy": {
        "name": "Content Security Policy",
        "severity": "high",
        "description": "CSP previne XSS e injeção de conteúdo.",
        "doc": "https://developer.mozilla.org/en-US/docs/Web/HTTP/CSP",
        "example": "Content-Security-Policy: default-src 'self'",
    },
    "x-frame-options": {
        "name": "X-Frame-Options",
        "severity": "medium",
        "description": "Previne clickjacking ao controlar embedding em iframes.",
        "doc": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/X-Frame-Options",
        "example": "X-Frame-Options: SAMEORIGIN",
    },
    "x-content-type-options": {
        "name": "X-Content-Type-Options",
        "severity": "medium",
        "description": "Previne MIME sniffing pelo navegador.",
        "doc": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/X-Content-Type-Options",
        "example": "X-Content-Type-Options: nosniff",
    },
    "referrer-policy": {
        "name": "Referrer-Policy",
        "severity": "low",
        "description": "Controla informações do Referer enviadas em requisições.",
        "doc": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Referrer-Policy",
        "example": "Referrer-Policy: strict-origin-when-cross-origin",
    },
    "permissions-policy": {
        "name": "Permissions-Policy",
        "severity": "low",
        "description": "Controla acesso a features do navegador (câmera, microfone, etc).",
        "doc": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Permissions-Policy",
        "example": "Permissions-Policy: geolocation=(), microphone=()",
    },
    "cross-origin-opener-policy": {
        "name": "Cross-Origin-Opener-Policy",
        "severity": "low",
        "description": "Isola contexto de navegação de documentos cross-origin.",
        "doc": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Cross-Origin-Opener-Policy",
        "example": "Cross-Origin-Opener-Policy: same-origin",
    },
}

SENSITIVE_FILES = [
    "/.env", "/.env.local", "/.env.production",
    "/wp-config.php", "/config.php", "/configuration.php",
    "/.git/HEAD", "/.git/config",
    "/backup.zip", "/backup.sql", "/dump.sql",
    "/phpinfo.php", "/info.php",
    "/admin/", "/wp-admin/",
    "/server-status", "/server-info",
    "/.htaccess",
]


class SecurityModule(BaseModule):
    name = "security"

    async def run(self, url: str, context: dict = None) -> ModuleResult:
        result = ModuleResult(module=self.name, success=True)
        base_url = get_base_url(url)
        parsed = urlparse(url)
        hostname = parsed.hostname

        # Run checks concurrently
        import asyncio
        ssl_info, headers_info, https_info, exposed_files, cors_info, dns_info = await asyncio.gather(
            self._check_ssl(hostname),
            self._check_headers(url),
            self._check_https_redirect(base_url, url),
            self._check_sensitive_files(base_url),
            self._check_cors(url),
            self._check_dns(hostname),
        )

        # --- SSL Issues ---
        if ssl_info.get("error"):
            result.add_issue("SEC_SSL_ERROR", "Erro ao verificar certificado SSL", "critical", "security",
                ssl_info["error"], "Site inseguro ou certificado inválido.",
                "Instale um certificado SSL válido e renovado.")
        elif ssl_info.get("expired"):
            result.add_issue("SEC_SSL_EXPIRED", "Certificado SSL expirado", "critical", "security",
                f"Certificado expirou em {ssl_info.get('not_after', '')}.",
                "Navegadores mostram alerta de segurança. Impacta SEO e conversões.",
                "Renove o certificado imediatamente.",
                doc_url="https://letsencrypt.org/", evidence=ssl_info)
        elif ssl_info.get("expires_soon"):
            days = ssl_info.get("days_remaining", 0)
            result.add_issue("SEC_SSL_EXPIRING_SOON", f"Certificado SSL expira em {days} dias", "high", "security",
                f"Certificado vence em {ssl_info.get('not_after', '')}.",
                "Se não renovado, navegadores bloquearão o acesso.",
                "Renove o certificado SSL com antecedência.",
                evidence=ssl_info)

        if ssl_info.get("self_signed"):
            result.add_issue("SEC_SSL_SELF_SIGNED", "Certificado SSL autoassinado", "high", "security",
                "Certificados autoassinados geram alertas de segurança nos navegadores.",
                "Usuários perdem confiança. SEO afetado.",
                "Use um certificado emitido por CA confiável (Let's Encrypt é gratuito).",
                doc_url="https://letsencrypt.org/")

        # --- Header Issues ---
        missing_headers = headers_info.get("missing", [])
        for header_key in missing_headers:
            h = SECURITY_HEADERS.get(header_key, {})
            result.add_issue(
                f"SEC_HEADER_MISSING_{header_key.upper().replace('-', '_')}",
                f"Header {h.get('name', header_key)} ausente",
                h.get("severity", "medium"),
                "security",
                h.get("description", ""),
                "Deixa o site vulnerável a ataques de segurança web.",
                f"Adicione o header: {header_key}: ...",
                h.get("example", ""),
                "low",
                h.get("doc", ""),
            )

        if headers_info.get("server_version_exposed"):
            result.add_issue("SEC_SERVER_VERSION_EXPOSED", "Versão do servidor exposta", "medium", "security",
                f"Header Server: {headers_info.get('server_header', '')} revela tecnologia e versão.",
                "Facilita ataques direcionados a vulnerabilidades conhecidas.",
                "Configure o servidor para não expor versão: ServerTokens Prod (Apache) ou server_tokens off (Nginx).",
                evidence={"server": headers_info.get("server_header", "")})

        if headers_info.get("php_version_exposed"):
            result.add_issue("SEC_PHP_VERSION_EXPOSED", "Versão do PHP exposta", "high", "security",
                f"Header X-Powered-By revela versão do PHP.",
                "Permite ataques direcionados a vulnerabilidades da versão do PHP.",
                "Adicione expose_php = Off no php.ini ou remova o header X-Powered-By.",
                evidence={"x_powered_by": headers_info.get("x_powered_by", "")})

        # --- HTTPS Issues ---
        if not https_info.get("uses_https"):
            result.add_issue("SEC_NO_HTTPS", "Site não usa HTTPS", "critical", "security",
                "O site está servindo conteúdo via HTTP não criptografado.",
                "Dados dos usuários expostos. Google penaliza sites sem HTTPS.",
                "Configure HTTPS e redirecione todo tráfego HTTP para HTTPS.",
                doc_url="https://web.dev/why-https-matters/")

        if https_info.get("no_redirect"):
            result.add_issue("SEC_HTTP_NO_REDIRECT", "HTTP não redireciona para HTTPS", "high", "security",
                "Acessar via HTTP não redireciona automaticamente para HTTPS.",
                "Usuários podem acessar versão insegura sem perceber.",
                "Configure redirecionamento 301 de HTTP para HTTPS.",
                "# Nginx\nreturn 301 https://$server_name$request_uri;")

        if https_info.get("mixed_content"):
            result.add_issue("SEC_MIXED_CONTENT", "Mixed Content detectado", "high", "security",
                "Recursos (imagens, scripts, CSS) sendo carregados via HTTP em página HTTPS.",
                "Navegadores bloqueiam ou alertam sobre mixed content. Vulnerabilidade de segurança.",
                "Atualize todas as referências de recursos para HTTPS ou use URLs relativas.",
                evidence={"mixed_resources": https_info.get("mixed_resources", [])[:5]})

        # --- Sensitive Files ---
        exposed = exposed_files.get("exposed", [])
        if exposed:
            result.add_issue("SEC_SENSITIVE_FILES", f"{len(exposed)} arquivo(s) sensível(is) acessível(is)", "critical", "security",
                "Arquivos sensíveis acessíveis publicamente podem expor credenciais, configurações ou código.",
                "Risco crítico de vazamento de dados, credenciais e comprometimento do servidor.",
                "Restrinja acesso a arquivos sensíveis via configuração do servidor.",
                "# Nginx\nlocation ~ /\\.env { deny all; }\nlocation ~ /\\.git { deny all; }",
                "high", evidence={"exposed_files": exposed})

        # --- CORS Issues ---
        if cors_info.get("wildcard_origin"):
            result.add_issue("SEC_CORS_WILDCARD", "CORS permite todas as origens (*)", "high", "security",
                "Access-Control-Allow-Origin: * permite qualquer domínio fazer requisições cross-origin.",
                "Expõe APIs a acesso não autorizado de qualquer site.",
                "Restrinja CORS a origens específicas e confiáveis.",
                'Access-Control-Allow-Origin: https://meusite.com.br')

        # --- DNS Issues ---
        if not dns_info.get("spf"):
            result.add_issue("SEC_DNS_NO_SPF", "SPF não configurado", "medium", "security",
                "SPF (Sender Policy Framework) evita que terceiros enviem emails em nome do seu domínio.",
                "Domínio suscetível a spoofing de email e phishing.",
                'Adicione registro TXT no DNS: v=spf1 include:_spf.google.com ~all',
                doc_url="https://www.cloudflare.com/learning/dns/dns-records/dns-spf-record/")

        if not dns_info.get("dmarc"):
            result.add_issue("SEC_DNS_NO_DMARC", "DMARC não configurado", "medium", "security",
                "DMARC especifica política de autenticação de email e reports.",
                "Sem DMARC, ataques de phishing com seu domínio são mais difíceis de detectar e bloquear.",
                'Adicione TXT em _dmarc.seudominio.com: v=DMARC1; p=quarantine; rua=mailto:dmarc@seudominio.com',
                doc_url="https://dmarc.org/")

        result.data = {
            "ssl": ssl_info,
            "headers": headers_info,
            "https": https_info,
            "sensitive_files": exposed_files,
            "cors": cors_info,
            "dns": dns_info,
        }

        result.score = self._calculate_score(result.issues)
        return result

    async def _check_ssl(self, hostname: str) -> dict:
        info = {
            "valid": False, "expired": False, "expires_soon": False,
            "self_signed": False, "days_remaining": 0,
            "not_before": "", "not_after": "", "issuer": "",
            "subject": "", "san": [], "algorithm": "", "error": "",
        }
        if not hostname:
            info["error"] = "Hostname inválido"
            return info
        try:
            ctx = ssl.create_default_context()
            with socket.create_connection((hostname, 443), timeout=10) as sock:
                with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                    cert = ssock.getpeercert()

            not_after = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
            not_before = datetime.strptime(cert["notBefore"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
            now = datetime.now(timezone.utc)
            days_remaining = (not_after - now).days

            issuer = dict(x[0] for x in cert.get("issuer", []))
            subject = dict(x[0] for x in cert.get("subject", []))

            san = [v for k, v in cert.get("subjectAltName", []) if k == "DNS"]

            info.update({
                "valid": True,
                "expired": days_remaining < 0,
                "expires_soon": 0 <= days_remaining <= 30,
                "days_remaining": days_remaining,
                "not_before": not_before.isoformat(),
                "not_after": not_after.isoformat(),
                "issuer": issuer.get("organizationName", issuer.get("commonName", "")),
                "issuer_cn": issuer.get("commonName", ""),
                "subject_cn": subject.get("commonName", ""),
                "san": san[:10],
                "self_signed": issuer.get("commonName", "") == subject.get("commonName", ""),
            })
        except ssl.SSLCertVerificationError as e:
            info["error"] = f"Certificado inválido: {e}"
        except Exception as e:
            info["error"] = str(e)
        return info

    async def _check_headers(self, url: str) -> dict:
        info = {
            "present": {}, "missing": [], "values": {},
            "server_header": "", "server_version_exposed": False,
            "x_powered_by": "", "php_version_exposed": False,
        }
        try:
            async with build_http_client(timeout=15, follow_redirects=True) as client:
                resp = await client.get(url)
                headers_lower = {k.lower(): v for k, v in resp.headers.items()}

                for key in SECURITY_HEADERS:
                    if key in headers_lower:
                        info["present"][key] = headers_lower[key]
                        info["values"][key] = headers_lower[key]
                    else:
                        info["missing"].append(key)

                server = headers_lower.get("server", "")
                info["server_header"] = server
                info["server_version_exposed"] = bool(
                    re.search(r"\d+\.\d+", server)
                )

                x_powered = headers_lower.get("x-powered-by", "")
                info["x_powered_by"] = x_powered
                info["php_version_exposed"] = "php/" in x_powered.lower()

        except Exception as e:
            info["error"] = str(e)
        return info

    async def _check_https_redirect(self, base_url: str, original_url: str) -> dict:
        info = {
            "uses_https": original_url.startswith("https://"),
            "no_redirect": False,
            "mixed_content": False,
            "mixed_resources": [],
        }
        try:
            http_url = base_url.replace("https://", "http://")
            async with build_http_client(timeout=10, follow_redirects=False) as client:
                resp = await client.get(http_url)
                if resp.status_code not in (301, 302, 307, 308):
                    info["no_redirect"] = True

            if info["uses_https"]:
                async with build_http_client(timeout=15, follow_redirects=True) as client:
                    resp = await client.get(original_url)
                    html = resp.text
                    mixed = re.findall(r'src=["\']http://[^"\']+["\']|href=["\']http://[^"\']+["\']', html)
                    info["mixed_content"] = bool(mixed)
                    info["mixed_resources"] = mixed[:10]
        except Exception:
            pass
        return info

    async def _check_sensitive_files(self, base_url: str) -> dict:
        import asyncio
        exposed = []
        accessible = []

        async def check_file(path: str):
            try:
                async with build_http_client(timeout=5, follow_redirects=False) as client:
                    resp = await client.get(base_url + path)
                    if resp.status_code == 200 and len(resp.content) > 10:
                        exposed.append({"path": path, "status": resp.status_code, "size": len(resp.content)})
                    elif resp.status_code < 400:
                        accessible.append({"path": path, "status": resp.status_code})
            except Exception:
                pass

        await asyncio.gather(*[check_file(f) for f in SENSITIVE_FILES])
        return {"exposed": exposed, "accessible": accessible}

    async def _check_cors(self, url: str) -> dict:
        info = {"wildcard_origin": False, "cors_headers": {}}
        try:
            async with build_http_client(timeout=10) as client:
                resp = await client.options(url, headers={"Origin": "https://evil.example.com"})
                acao = resp.headers.get("access-control-allow-origin", "")
                info["cors_headers"] = {
                    "access-control-allow-origin": acao,
                    "access-control-allow-methods": resp.headers.get("access-control-allow-methods", ""),
                    "access-control-allow-credentials": resp.headers.get("access-control-allow-credentials", ""),
                }
                info["wildcard_origin"] = acao == "*"
        except Exception:
            pass
        return info

    async def _check_dns(self, hostname: str) -> dict:
        info = {"spf": False, "dkim": False, "dmarc": False, "mx": False, "dnssec": False}
        if not hostname:
            return info
        try:
            import dns.resolver
            # Extract root domain
            parts = hostname.split(".")
            if len(parts) >= 2:
                domain = ".".join(parts[-2:])
            else:
                domain = hostname

            # SPF
            try:
                answers = dns.resolver.resolve(domain, "TXT")
                for r in answers:
                    if "v=spf1" in str(r):
                        info["spf"] = True
                        break
            except Exception:
                pass

            # DMARC
            try:
                answers = dns.resolver.resolve(f"_dmarc.{domain}", "TXT")
                for r in answers:
                    if "v=dmarc1" in str(r).lower():
                        info["dmarc"] = True
                        break
            except Exception:
                pass

            # MX
            try:
                dns.resolver.resolve(domain, "MX")
                info["mx"] = True
            except Exception:
                pass

        except ImportError:
            pass
        except Exception:
            pass
        return info

    def _calculate_score(self, issues: list) -> float:
        score = 100.0
        penalties = {"critical": 20, "high": 10, "medium": 5, "low": 2}
        for issue in issues:
            score -= penalties.get(issue.get("severity", "low"), 2)
        return max(0.0, min(100.0, round(score, 1)))
