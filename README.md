**English** · [Português](README.pt-BR.md)

# SiteAudit Pro

A full technical website audit tool with a visual dashboard: it crawls a site, runs
18 analysis modules and exports professional reports in PDF, DOCX, XLSX, CSV, HTML,
Markdown and JSON.

---

## Features

- **Async crawler**: crawls hundreds of pages while respecting `robots.txt`, depth limits
  and query-string variants
- **18 analysis modules**: SEO, Performance (Core Web Vitals), Security (HTTP headers),
  Accessibility (WCAG 2.1), HTML, CSS, JavaScript, Links, Images, Technologies,
  Lighthouse, Traffic and more
- **React dashboard** with per-category scores, radar chart, issues by severity, and
  dedicated SEO and Accessibility views
- **Live progress** via Server-Sent Events (SSE): follow the crawl in real time
- **Professional exports** in 7 formats. The PDF, rendered with Playwright/Chromium,
  includes a cover page, numbered sections, metric tables, a plain-language
  "client reading" and a next-steps plan
- **Per-domain history**: compare audits over time
- **Optional AI summary** and recommendations (requires an Anthropic API key)

---

## Tech stack

### Backend
| Layer | Stack |
|-------|-------|
| API | Python 3.12 · FastAPI · Uvicorn |
| Database | SQLite · SQLAlchemy (async) · aiosqlite |
| Crawling | httpx · BeautifulSoup4 · Playwright |
| Export | Playwright (PDF) · python-docx · openpyxl · Jinja2 |
| Utilities | tldextract · dnspython · pyOpenSSL · cssutils |

### Frontend
| Layer | Stack |
|-------|-------|
| UI | React 19 · TypeScript · Vite |
| Styling | Tailwind CSS |
| State | TanStack Query (React Query) |
| Charts | Recharts |
| Routing | React Router v7 |

---

## Project structure

```
siteaudit/
├── backend/
│   ├── app/
│   │   ├── api/routes/        # FastAPI endpoints (audits, export, history)
│   │   ├── models/            # SQLAlchemy models (Audit, AuditIssue)
│   │   ├── modules/           # 18 analysis modules
│   │   │   ├── crawler/       # Async crawler
│   │   │   ├── seo/           # Title, meta, canonical, headings, OG, Schema
│   │   │   ├── performance/   # Core Web Vitals, opportunities
│   │   │   ├── security/      # HTTP headers, SSL
│   │   │   ├── accessibility/ # WCAG 2.1, ARIA, landmarks
│   │   │   ├── export_module/ # PDF/DOCX/XLSX/CSV/HTML/MD/JSON
│   │   │   └── ...
│   │   ├── schemas/           # Pydantic schemas (request/response)
│   │   ├── services/          # Audit orchestrator
│   │   └── utils/             # HTTP helpers, URL normalization
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── pages/             # HomePage, AuditPage, ProgressPage, HistoryPage
│   │   ├── components/ui/     # ScoreRing, ScoreBar, StatCard
│   │   ├── api/client.ts      # REST API client
│   │   └── types/audit.ts     # TypeScript types
│   ├── package.json
│   └── vite.config.ts
├── docker-compose.yml
├── start_backend.ps1          # Quick start on Windows
├── start_backend.bat
└── .env.example
```

---

## Getting started

### Prerequisites

- Python 3.12+
- Node.js 18+
- Git

### 1. Backend

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Install Chromium (used for PDF generation)
playwright install chromium

# Start the server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

> **Windows:** use `start_backend.ps1` or `start_backend.bat`. They detect Python
> automatically and install dependencies if needed.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

### 3. With Docker (optional)

```bash
docker-compose up --build
```

---

## Environment variables

Copy `.env.example` to `.env` and adjust as needed:

```env
# Database (default: local SQLite)
DATABASE_URL=sqlite+aiosqlite:///./siteaudit.db

# Anthropic API key (for AI suggestions, optional)
ANTHROPIC_API_KEY=sk-ant-...

# Crawler settings
CRAWLER_MAX_PAGES=500
CRAWLER_MAX_DEPTH=10
```

---

## Usage

1. Open the dashboard at `http://localhost:3000`
2. Enter the URL of the site you want to audit
3. Wait for the crawl; progress is shown in real time
4. Browse the tabs: **Overview, SEO, Accessibility, Security, Performance, Issues**
5. Click **Export** to download the report in the format you need

### Export formats

| Format | Contents |
|--------|----------|
| **PDF** | Full professional report with cover, numbered sections, tables, interpretation and action plan |
| **DOCX** | Editable Word document with scores and issue list |
| **XLSX** | Excel workbook with a summary sheet and an issues sheet colored by severity |
| **CSV** | Issue list in tabular format |
| **HTML** | Standalone HTML report (opens in the browser) |
| **Markdown** | Structured text report, compatible with GitHub/Notion |
| **JSON** | Full audit data for integration with other tools |

---

## REST API

Interactive docs are available at `http://localhost:8000/docs` (Swagger UI).

### Main endpoints

```
POST   /api/v1/audits/                       Start a new audit
GET    /api/v1/audits/                       List audits
GET    /api/v1/audits/{id}                  Audit details
GET    /api/v1/audits/{id}/progress         Progress status
GET    /api/v1/audits/{id}/progress/stream  Real-time SSE stream
GET    /api/v1/audits/{id}/issues           List issues (paginated)
GET    /api/v1/audits/{id}/pages            List crawled pages
GET    /api/v1/export/{id}/{format}         Export report
GET    /api/v1/history/{domain}             Audit history for a domain
GET    /api/v1/history/{domain}/compare     Compare two audits
```

---

## Analysis modules

| # | Module | What it checks |
|---|--------|----------------|
| 01 | **Crawler** | Crawls every page, detects broken links |
| 02 | **SEO** | Title, meta description, canonical, headings, Open Graph, Schema.org, sitemap, robots.txt |
| 03 | **Performance** | Core Web Vitals (LCP, INP, CLS, FCP, TTFB), optimization opportunities |
| 04 | **Security** | HTTP headers (HSTS, CSP, X-Frame-Options), SSL/TLS, known vulnerabilities |
| 05 | **Accessibility** | WCAG 2.1, ARIA, landmarks, heading structure, images without ALT |
| 06 | **HTML** | W3C validation, obsolete elements, semantic structure |
| 07 | **CSS** | Unminified files, inefficient selectors, render-blocking resources |
| 08 | **JavaScript** | Unminified files, oversized bundles, render-blocking resources |
| 09 | **Links** | Broken links, redirects, external links without `rel="noopener"` |
| 10 | **Images** | Images without ALT or dimensions, heavy formats |
| 11 | **Technologies** | Detected stack (CMS, frameworks, CDN, analytics) |
| 12 | **Lighthouse** | Google Lighthouse metrics integration |
| 13 | **Traffic** | Traffic estimates from external sources |
| 14 | **History** | Audit comparison over time |
| 15 | **Scoring** | Weighted scores per category |
| 16 | **Recommendations** | Suggestions prioritized by impact |
| 17 | **Export** | Report generation in 7 formats |
| 18 | **AI** | AI-generated summary and recommendations (requires an Anthropic key) |

---

## License

[MIT License](LICENSE): free to use, modify and distribute.

---

*Built by [Estevão Souza](https://github.com/estevaosouuza)*
