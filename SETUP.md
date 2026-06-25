# SiteAudit Pro — Guia de Instalação

## Pré-requisitos

- Python 3.12+
- Node.js 18+ (para Lighthouse)
- Git

## 1. Instalar dependências Python

```bash
cd backend
pip install -r requirements.txt
```

## 2. Instalar Playwright

```bash
playwright install chromium
playwright install-deps chromium
```

## 3. Instalar Lighthouse CLI

```bash
npm install -g lighthouse
```

## 4. Configurar variáveis de ambiente

```bash
cp .env.example .env
# Edite .env e configure as API keys que desejar
```

## 5. Iniciar o servidor

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

Acesse:
- **API**: http://localhost:8000
- **Docs (Swagger)**: http://localhost:8000/docs
- **Docs (ReDoc)**: http://localhost:8000/redoc

---

## Uso via API

### Iniciar auditoria

```bash
curl -X POST http://localhost:8000/api/v1/audits/ \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://exemplo.com.br",
    "options": {
      "max_pages": 100,
      "render_javascript": false,
      "run_lighthouse": true,
      "run_ai_summary": false
    }
  }'
```

Retorna `audit_id`.

### Acompanhar progresso (SSE)

```
GET /api/v1/audits/{audit_id}/progress/stream
```

### Ver resultado completo

```
GET /api/v1/audits/{audit_id}
```

### Listar problemas

```
GET /api/v1/audits/{audit_id}/issues?severity=critical
```

### Exportar relatório

```
GET /api/v1/export/{audit_id}/pdf
GET /api/v1/export/{audit_id}/docx
GET /api/v1/export/{audit_id}/xlsx
GET /api/v1/export/{audit_id}/json
GET /api/v1/export/{audit_id}/html
GET /api/v1/export/{audit_id}/csv
GET /api/v1/export/{audit_id}/markdown
```

### Histórico de um domínio

```
GET /api/v1/history/exemplo.com.br
```

### Comparar auditorias

```
GET /api/v1/history/exemplo.com.br/compare?audit_id_a=1&audit_id_b=2
```

---

## Docker

```bash
cp .env.example .env
docker-compose up -d
```

---

## Módulos disponíveis

| # | Módulo | Descrição |
|---|--------|-----------|
| 1 | Crawler | Rastreamento inteligente com detecção de loops e páginas órfãs |
| 2 | Performance | TTFB, Core Web Vitals, recursos, compressão, HTTP/2 |
| 3 | SEO | Meta tags, headings, schema.org, Open Graph, sitemap |
| 4 | Segurança | SSL, headers de segurança, DNS, OWASP passivo, arquivos sensíveis |
| 5 | Links | Internos, externos, quebrados, redirecionamentos |
| 6 | Imagens | ALT, lazy load, peso, formato, imagens quebradas |
| 7 | CSS | Quantidade, peso, minificação, inline |
| 8 | JavaScript | Async/defer, minificação, render blocking, bibliotecas |
| 9 | HTML | DOCTYPE, charset, viewport, lang, tags obsoletas |
| 10 | Acessibilidade | WCAG 2.1, ARIA, labels, headings, contraste |
| 11 | Tecnologias | CMS, frameworks, analytics, CDN, fontes |
| 12 | Lighthouse | Performance, SEO, Acessibilidade, Best Practices, PWA |
| 13 | Pontuação | Score 0-100 por categoria + score geral ponderado |
| 14 | Recomendações | Priorização, quick wins, plano de ação |
| 15 | Tráfego | Estimativas via DataForSEO, Ahrefs, Semrush, Moz |
| 16 | IA (Claude) | Resumo executivo, análise e recomendações por IA |
| 17 | Exportação | PDF, DOCX, XLSX, CSV, JSON, HTML, Markdown |
| 18 | Histórico | Comparação entre auditorias, evolução de scores |

## API Keys opcionais

| Serviço | Variável | Para que serve |
|---------|----------|----------------|
| Anthropic | `ANTHROPIC_API_KEY` | Módulo 16 — IA para recomendações |
| DataForSEO | `DATAFORSEO_LOGIN` + `DATAFORSEO_PASSWORD` | Módulo 15 — Tráfego e palavras-chave |
| Ahrefs | `AHREFS_API_KEY` | Módulo 15 — Backlinks e autoridade |
| Semrush | `SEMRUSH_API_KEY` | Módulo 15 — Tráfego orgânico |
| Moz | `MOZ_ACCESS_ID` + `MOZ_SECRET_KEY` | Módulo 15 — Domain Authority |
