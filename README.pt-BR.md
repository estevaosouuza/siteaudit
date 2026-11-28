[English](README.md) · **Português**

# SiteAudit Pro

Ferramenta completa de auditoria técnica de sites com painel visual, rastreamento de páginas, análise em 18 módulos e exportação de relatórios profissionais em PDF, DOCX, XLSX, CSV, HTML, Markdown e JSON.

---

## Funcionalidades

- **Crawler assíncrono** — rastreia até centenas de páginas respeitando `robots.txt`, limite de profundidade e controle de variantes por query string
- **18 módulos de análise**: SEO, Performance (Core Web Vitals), Segurança (cabeçalhos HTTP), Acessibilidade (WCAG 2.1), HTML, CSS, JavaScript, Links, Imagens, Tecnologias, Lighthouse, Tráfego e mais
- **Dashboard React** com scores por categoria, radar chart, listagem de issues por severidade, abas visuais de SEO e Acessibilidade
- **Streaming de progresso** via Server-Sent Events (SSE) — acompanhe o rastreamento em tempo real
- **Exportação profissional** em 7 formatos — o PDF gerado por Playwright/Chromium tem capa, seções numeradas, tabelas de métricas, texto interpretativo ("Leitura para o cliente") e plano de próximas etapas
- **Histórico por domínio** — compare auditorias ao longo do tempo

---

## Tecnologias

### Backend
| Camada | Stack |
|--------|-------|
| API | Python 3.12 · FastAPI · Uvicorn |
| Banco de dados | SQLite · SQLAlchemy (async) · aiosqlite |
| Crawling | httpx · BeautifulSoup4 · Playwright |
| Exportação | Playwright (PDF) · python-docx · openpyxl · Jinja2 |
| Utilitários | tldextract · dnspython · pyOpenSSL · cssutils |

### Frontend
| Camada | Stack |
|--------|-------|
| UI | React 19 · TypeScript · Vite |
| Estilo | Tailwind CSS |
| Estado | TanStack Query (React Query) |
| Gráficos | Recharts |
| Roteamento | React Router v7 |

---

## Estrutura do projeto

```
siteaudit/
├── backend/
│   ├── app/
│   │   ├── api/routes/        # Endpoints FastAPI (audits, export, history)
│   │   ├── models/            # Modelos SQLAlchemy (Audit, AuditIssue)
│   │   ├── modules/           # 18 módulos de análise
│   │   │   ├── crawler/       # Rastreador assíncrono
│   │   │   ├── seo/           # Title, meta, canonical, headings, OG, Schema
│   │   │   ├── performance/   # Core Web Vitals, oportunidades
│   │   │   ├── security/      # Cabeçalhos HTTP, SSL
│   │   │   ├── accessibility/ # WCAG 2.1, ARIA, landmarks
│   │   │   ├── export_module/ # PDF/DOCX/XLSX/CSV/HTML/MD/JSON
│   │   │   └── ...
│   │   ├── schemas/           # Schemas Pydantic (request/response)
│   │   ├── services/          # Orquestrador de auditoria
│   │   └── utils/             # HTTP helpers, normalização de URL
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── pages/             # HomePage, AuditPage, ProgressPage, HistoryPage
│   │   ├── components/ui/     # ScoreRing, ScoreBar, StatCard
│   │   ├── api/client.ts      # Chamadas à API REST
│   │   └── types/audit.ts     # Tipos TypeScript
│   ├── package.json
│   └── vite.config.ts
├── docker-compose.yml
├── start_backend.ps1          # Inicialização rápida no Windows
├── start_backend.bat
└── .env.example
```

---

## Instalação e execução

### Pré-requisitos

- Python 3.12+
- Node.js 18+
- Git

### 1. Backend

```bash
cd backend

# Instalar dependências
pip install -r requirements.txt

# Instalar o navegador Chromium (para geração de PDF)
playwright install chromium

# Iniciar o servidor
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

> **Windows:** use o script `start_backend.ps1` ou `start_backend.bat` — eles detectam o Python automaticamente e instalam as dependências se necessário.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Acesse: [http://localhost:3000](http://localhost:3000)

### 3. Via Docker (opcional)

```bash
docker-compose up --build
```

---

## Variáveis de ambiente

Copie `.env.example` para `.env` e ajuste conforme necessário:

```env
# Banco de dados (padrão: SQLite local)
DATABASE_URL=sqlite+aiosqlite:///./siteaudit.db

# Chave da API Anthropic (para sugestões por IA — opcional)
ANTHROPIC_API_KEY=sk-ant-...

# Configurações do crawler
CRAWLER_MAX_PAGES=500
CRAWLER_MAX_DEPTH=10
```

---

## Como usar

1. Abra o painel em `http://localhost:3000`
2. Digite a URL do site que deseja auditar
3. Aguarde o rastreamento — o progresso é exibido em tempo real
4. Navegue pelas abas: **Visão Geral, SEO, Acessibilidade, Segurança, Performance, Issues**
5. Clique em **Exportar** para baixar o relatório no formato desejado

### Formatos de exportação

| Formato | Conteúdo |
|---------|----------|
| **PDF** | Relatório profissional completo com capa, seções numeradas, tabelas, análise interpretativa e plano de ação |
| **DOCX** | Documento Word editável com scores e lista de problemas |
| **XLSX** | Planilha Excel com aba de resumo e aba de problemas colorida por severidade |
| **CSV** | Lista de problemas em formato tabulado |
| **HTML** | Relatório HTML standalone (abre no navegador) |
| **Markdown** | Relatório em texto estruturado, compatível com GitHub/Notion |
| **JSON** | Dados completos da auditoria para integração com outras ferramentas |

---

## API REST

A documentação interativa está disponível em `http://localhost:8000/docs` (Swagger UI).

### Endpoints principais

```
POST   /api/v1/audits/                       Iniciar nova auditoria
GET    /api/v1/audits/                       Listar auditorias
GET    /api/v1/audits/{id}                  Detalhes da auditoria
GET    /api/v1/audits/{id}/progress         Status do progresso
GET    /api/v1/audits/{id}/progress/stream  Streaming SSE em tempo real
GET    /api/v1/audits/{id}/issues           Listar issues (paginado)
GET    /api/v1/audits/{id}/pages            Listar páginas rastreadas
GET    /api/v1/export/{id}/{format}         Exportar relatório
GET    /api/v1/history/{domain}             Histórico de auditorias do domínio
GET    /api/v1/history/{domain}/compare     Comparar duas auditorias
```

---

## Módulos de análise

| # | Módulo | O que analisa |
|---|--------|---------------|
| 01 | **Crawler** | Rastreamento de todas as páginas, detecção de links quebrados |
| 02 | **SEO** | Title, meta description, canonical, headings, Open Graph, Schema.org, sitemap, robots.txt |
| 03 | **Performance** | Core Web Vitals (LCP, INP, CLS, FCP, TTFB), oportunidades de otimização |
| 04 | **Segurança** | Cabeçalhos HTTP (HSTS, CSP, X-Frame-Options), SSL/TLS, vulnerabilidades conhecidas |
| 05 | **Acessibilidade** | WCAG 2.1, ARIA, landmarks, estrutura de headings, imagens sem ALT |
| 06 | **HTML** | Validação W3C, elementos obsoletos, estrutura semântica |
| 07 | **CSS** | Arquivos não minificados, seletores ineficientes, recursos bloqueantes |
| 08 | **JavaScript** | Arquivos não minificados, tamanho excessivo, recursos bloqueantes |
| 09 | **Links** | Links quebrados, redirecionamentos, links externos sem `rel="noopener"` |
| 10 | **Imagens** | Imagens sem ALT, sem dimensões, formatos pesados |
| 11 | **Tecnologias** | Stack detectada (CMS, frameworks, CDN, analytics) |
| 12 | **Lighthouse** | Integração com métricas do Google Lighthouse |
| 13 | **Tráfego** | Estimativas de tráfego via fontes externas |
| 14 | **Histórico** | Comparação de auditorias ao longo do tempo |
| 15 | **Scoring** | Cálculo de scores ponderados por categoria |
| 16 | **Recomendações** | Sugestões priorizadas por impacto |
| 17 | **Exportação** | Geração de relatórios em 7 formatos |
| 18 | **IA** | Resumo e recomendações geradas por IA (requer chave Anthropic) |

---

## Licença

[MIT License](LICENSE): sinta-se livre para usar, modificar e distribuir.

---

*Desenvolvido por [Estevão Souza](https://github.com/estevaosouuza)*
