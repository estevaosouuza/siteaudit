"""
Módulo 17 — Exportação
Formatos: PDF, DOCX, XLSX, CSV, JSON, HTML, Markdown
"""
import csv
import json
import io
from datetime import datetime
from typing import Any

from jinja2 import Environment, BaseLoader


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>Relatório de Auditoria — {{ domain }}</title>
<style>
/* ── Reset & base ── */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: 'Segoe UI', Arial, sans-serif; color: #1a1a2e; background: #fff; font-size: 13px; line-height: 1.6; }

/* ── Print ── */
@media print {
  .page-break { page-break-before: always; }
  .no-print { display: none; }
  body { font-size: 11px; }
}

/* ── Layout ── */
.container { max-width: 860px; margin: 0 auto; }
.page-break { page-break-before: always; margin-top: 0; }

/* ── Cover ── */
.cover {
  background: linear-gradient(160deg, #0f172a 0%, #1e3a5f 60%, #1a4a7a 100%);
  color: #fff;
  padding: 70px 60px 60px;
  min-height: 320px;
  position: relative;
}
.cover-logo {
  font-size: 11px; font-weight: 700; letter-spacing: 3px;
  text-transform: uppercase; opacity: 0.5; margin-bottom: 48px;
}
.cover-title { font-size: 30px; font-weight: 700; line-height: 1.2; margin-bottom: 10px; }
.cover-domain { font-size: 17px; color: #93c5fd; font-weight: 600; margin-bottom: 6px; }
.cover-date { font-size: 12px; opacity: 0.55; margin-bottom: 48px; }
.cover-score-row { display: flex; gap: 24px; flex-wrap: wrap; }
.cover-score-box {
  background: rgba(255,255,255,0.08);
  border: 1px solid rgba(255,255,255,0.15);
  border-radius: 10px;
  padding: 14px 22px;
  text-align: center;
  min-width: 90px;
}
.cover-score-box .num { font-size: 32px; font-weight: 800; line-height: 1; }
.cover-score-box .lbl { font-size: 10px; opacity: 0.6; text-transform: uppercase; letter-spacing: 1px; margin-top: 4px; }
.num-A, .num-B { color: #4ade80; }
.num-C { color: #fbbf24; }
.num-D, .num-F { color: #f87171; }

/* ── Section header ── */
.section-header {
  display: flex; align-items: center; gap: 14px;
  padding: 26px 36px 18px;
  border-bottom: 2px solid #e5e7eb;
  background: #fff;
}
.section-num {
  background: #1e3a5f; color: #fff;
  border-radius: 50%; width: 34px; height: 34px;
  display: flex; align-items: center; justify-content: center;
  font-size: 13px; font-weight: 700; flex-shrink: 0;
}
.section-title { font-size: 18px; font-weight: 700; color: #0f172a; }
.section-source { font-size: 11px; color: #94a3b8; margin-top: 2px; }
.section-score-badge {
  margin-left: auto;
  font-size: 22px; font-weight: 800;
  padding: 4px 14px;
  border-radius: 8px;
}
.badge-A, .badge-B { background: #dcfce7; color: #15803d; }
.badge-C { background: #fef9c3; color: #92400e; }
.badge-D, .badge-F { background: #fee2e2; color: #991b1b; }

/* ── Content block ── */
.content { padding: 20px 36px; }

/* ── Table ── */
table { width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 12px; }
th {
  background: #1e3a5f; color: #fff;
  padding: 9px 12px; text-align: left; font-weight: 600;
  font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px;
}
td { padding: 8px 12px; border-bottom: 1px solid #e5e7eb; vertical-align: top; }
tr:nth-child(even) td { background: #f8fafc; }
.td-metric { font-weight: 600; color: #0f172a; white-space: nowrap; }
.td-value { color: #1e3a5f; font-weight: 700; }
.td-obs { color: #64748b; font-size: 11px; }

/* ── Client reading box ── */
.reading-box {
  background: #f0f9ff;
  border-left: 4px solid #3b82f6;
  border-radius: 0 8px 8px 0;
  padding: 14px 18px;
  margin: 16px 0 4px;
}
.reading-box .reading-title {
  font-size: 10px; font-weight: 700; text-transform: uppercase;
  letter-spacing: 1px; color: #3b82f6; margin-bottom: 6px;
}
.reading-box p { color: #334155; font-size: 12px; line-height: 1.65; }
.reading-box p + p { margin-top: 6px; }

/* ── Highlight box ── */
.highlight-box {
  background: #fffbeb;
  border: 1px solid #fcd34d;
  border-radius: 8px;
  padding: 12px 16px;
  margin: 10px 0;
  font-size: 12px;
  color: #92400e;
}
.highlight-box strong { color: #78350f; }

.success-box {
  background: #f0fdf4;
  border: 1px solid #86efac;
  border-radius: 8px;
  padding: 12px 16px;
  margin: 10px 0;
  font-size: 12px;
  color: #14532d;
}

/* ── Status chip ── */
.chip {
  display: inline-block; padding: 2px 9px; border-radius: 99px;
  font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px;
}
.chip-ok { background: #dcfce7; color: #15803d; }
.chip-warn { background: #fef9c3; color: #854d0e; }
.chip-err { background: #fee2e2; color: #991b1b; }
.chip-info { background: #dbeafe; color: #1d4ed8; }

/* ── Score grid (executive summary) ── */
.score-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 16px 0; }
.score-cell {
  border: 1px solid #e2e8f0; border-radius: 10px;
  padding: 14px 10px; text-align: center;
}
.score-cell .sc-num { font-size: 28px; font-weight: 800; line-height: 1; }
.score-cell .sc-lbl { font-size: 10px; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; margin-top: 5px; }
.sc-good { color: #16a34a; }
.sc-ok { color: #d97706; }
.sc-bad { color: #dc2626; }

/* ── Issues ── */
.issue-item {
  border-left: 4px solid #e2e8f0;
  padding: 12px 16px;
  margin-bottom: 10px;
  background: #fafafa;
  border-radius: 0 8px 8px 0;
}
.issue-item.critical { border-left-color: #dc2626; background: #fff5f5; }
.issue-item.high { border-left-color: #ea580c; background: #fff8f5; }
.issue-item.medium { border-left-color: #d97706; background: #fffdf5; }
.issue-item.low { border-left-color: #65a30d; background: #f7fff0; }
.issue-meta { display: flex; gap: 8px; align-items: center; margin-bottom: 5px; flex-wrap: wrap; }
.issue-title { font-weight: 700; font-size: 13px; color: #0f172a; margin-bottom: 4px; }
.issue-desc { font-size: 12px; color: #475569; margin-bottom: 6px; }
.issue-fix { font-size: 12px; color: #166534; background: #f0fdf4; padding: 6px 10px; border-radius: 5px; }

/* ── Footer ── */
.footer {
  text-align: center; padding: 24px 36px;
  font-size: 11px; color: #94a3b8;
  border-top: 1px solid #e5e7eb;
  margin-top: 24px;
}

/* ── Progress bar ── */
.pbar-wrap { background: #e5e7eb; border-radius: 99px; height: 7px; margin-top: 5px; overflow: hidden; }
.pbar-fill { height: 100%; border-radius: 99px; }

ul.bullets { padding-left: 18px; margin: 8px 0; }
ul.bullets li { font-size: 12px; color: #334155; margin-bottom: 4px; }

.h2-sub { font-size: 13px; font-weight: 700; color: #1e3a5f; margin: 16px 0 8px; border-bottom: 1px solid #e2e8f0; padding-bottom: 4px; }
</style>
</head>
<body>

<!-- ══════════════ COVER ══════════════ -->
<div class="cover">
  <div class="cover-logo">SiteAudit Pro — Relatório Técnico</div>
  <div class="cover-title">Relatório de Auditoria de Site</div>
  <div class="cover-domain">{{ domain }}</div>
  <div class="cover-date">{{ url }} &nbsp;·&nbsp; Gerado em {{ date }}</div>

  <div class="cover-score-row">
    <div class="cover-score-box">
      <div class="num num-{{ grade }}">{{ overall_score|round|int }}</div>
      <div class="lbl">Score Geral</div>
    </div>
    {% for cat, score in category_scores.items() if score is not none %}
    <div class="cover-score-box">
      <div class="num num-{{ get_grade(score) }}">{{ score|round|int }}</div>
      <div class="lbl">{{ cat }}</div>
    </div>
    {% endfor %}
  </div>
</div>

<!-- ══════════════ EXECUTIVE SUMMARY ══════════════ -->
<div class="container">
<div class="content" style="padding-top:28px">
  <p class="h2-sub">Resumo Executivo</p>
  <div class="score-grid">
    <div class="score-cell">
      <div class="sc-num {{ 'sc-good' if total_pages > 0 else 'sc-ok' }}">{{ total_pages }}</div>
      <div class="sc-lbl">Páginas rastreadas</div>
    </div>
    <div class="score-cell">
      <div class="sc-num {{ 'sc-bad' if issues_critical > 0 else ('sc-ok' if total_issues > 5 else 'sc-good') }}">{{ total_issues }}</div>
      <div class="sc-lbl">Problemas encontrados</div>
    </div>
    <div class="score-cell">
      <div class="sc-num {{ 'sc-bad' if issues_critical > 0 else 'sc-good' }}">{{ issues_critical }}</div>
      <div class="sc-lbl">Críticos</div>
    </div>
    <div class="score-cell">
      <div class="sc-num {{ 'sc-ok' if issues_high > 0 else 'sc-good' }}">{{ issues_high }}</div>
      <div class="sc-lbl">Alta prioridade</div>
    </div>
  </div>

  {% if issues_critical > 0 %}
  <div class="highlight-box">
    <strong>⚠ Atenção:</strong> Foram detectados <strong>{{ issues_critical }} problema(s) crítico(s)</strong> que devem ser corrigidos com prioridade máxima, pois impactam diretamente o funcionamento ou a indexação do site.
  </div>
  {% elif issues_high > 0 %}
  <div class="highlight-box">
    <strong>📌 Pontos de atenção:</strong> Há <strong>{{ issues_high }} problema(s) de alta prioridade</strong>. Corrigi-los representa o maior ganho no curto prazo para SEO, performance e experiência do usuário.
  </div>
  {% else %}
  <div class="success-box">
    <strong>✅ Bom resultado geral:</strong> Nenhum problema crítico ou de alta severidade foi detectado nesta auditoria. Foque nos ajustes de média e baixa prioridade para ganhos adicionais.
  </div>
  {% endif %}
</div>

<!-- ══════════════ 00 — DISPONIBILIDADE (UPTIME) ══════════════ -->
{% if uptime %}
<div class="page-break"></div>
<div class="section-header">
  <div class="section-num" style="background:#0369a1;font-size:10px;letter-spacing:0">UP</div>
  <div>
    <div class="section-title">Disponibilidade do Site</div>
    <div class="section-source">Fonte: UptimeRobot — Período: {{ uptime.date_range.start }} a {{ uptime.date_range.end }} ({{ uptime.date_range.days }} dias monitorados)</div>
  </div>
  <div class="section-score-badge {{ 'badge-A' if uptime.uptime_pct >= 99.5 else ('badge-C' if uptime.uptime_pct >= 95 else 'badge-F') }}">{{ '%.2f'|format(uptime.uptime_pct) }}%</div>
</div>
<div class="content">
  <p class="h2-sub">Resumo de incidentes</p>
  <table>
    <tr><th>Métrica</th><th>Valor</th><th>Observação</th></tr>
    <tr>
      <td class="td-metric">Total de incidentes</td>
      <td class="td-value">{{ uptime.total_incidents }}</td>
      <td class="td-obs">Eventos de indisponibilidade no período</td>
    </tr>
    <tr>
      <td class="td-metric">Uptime estimado</td>
      <td class="td-value"><strong>{{ '%.3f'|format(uptime.uptime_pct) }}%</strong></td>
      <td class="td-obs">{{ 'Excelente — acima de 99,5%' if uptime.uptime_pct >= 99.5 else ('Adequado — acima de 95%' if uptime.uptime_pct >= 95 else 'Crítico — abaixo de 95%') }}</td>
    </tr>
    <tr>
      <td class="td-metric">Tempo total em incidente</td>
      <td class="td-value">{{ (uptime.duration_stats.total_seconds / 3600)|round(1) }}h</td>
      <td class="td-obs">{{ uptime.duration_stats.total_seconds }} segundos acumulados</td>
    </tr>
    <tr>
      <td class="td-metric">Duração média por incidente</td>
      <td class="td-value">{{ (uptime.duration_stats.avg_seconds / 60)|round(1) }} min</td>
      <td class="td-obs">Mediana: {{ (uptime.duration_stats.median_seconds / 60)|round(1) }} min</td>
    </tr>
    <tr>
      <td class="td-metric">Incidentes prolongados (p95)</td>
      <td class="td-value">{{ (uptime.duration_stats.p95_seconds / 60)|round(1) }} min</td>
      <td class="td-obs">Maior incidente: {{ (uptime.duration_stats.max_seconds / 60)|round(1) }} min</td>
    </tr>
  </table>

  {% if uptime.causes %}
  <p class="h2-sub">Causas dos incidentes</p>
  <table>
    <tr><th>Motivo</th><th>Ocorrências</th><th>Proporção</th></tr>
    {% for cause, count in uptime.causes.items() %}
    <tr>
      <td class="td-metric">{{ cause }}</td>
      <td class="td-value">{{ count }}</td>
      <td class="td-obs">{{ '%.1f'|format(count / uptime.total_incidents * 100) }}%</td>
    </tr>
    {% endfor %}
  </table>
  {% endif %}

  {% if uptime.peak_days or uptime.peak_hours %}
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-top:8px">
    {% if uptime.peak_days %}
    <div>
      <p class="h2-sub">Dias com mais incidentes</p>
      <table>
        <tr><th>Data</th><th>Incidentes</th></tr>
        {% for day in uptime.peak_days %}
        <tr><td class="td-metric">{{ day.date }}</td><td class="td-value">{{ day.count }}</td></tr>
        {% endfor %}
      </table>
    </div>
    {% endif %}
    {% if uptime.peak_hours %}
    <div>
      <p class="h2-sub">Horários de pico (UTC)</p>
      <table>
        <tr><th>Horário</th><th>Incidentes</th></tr>
        {% for h in uptime.peak_hours %}
        <tr><td class="td-metric">{{ h.label }}</td><td class="td-value">{{ h.count }}</td></tr>
        {% endfor %}
      </table>
    </div>
    {% endif %}
  </div>
  {% endif %}

  <div class="reading-box">
    <div class="reading-title">📖 Leitura para o cliente</div>
    {% if uptime.uptime_pct >= 99.9 %}
    <p>O site apresentou <strong>disponibilidade excelente</strong> no período analisado ({{ '%.3f'|format(uptime.uptime_pct) }}%). Os {{ uptime.total_incidents }} incidentes foram pontuais e de curta duração. O padrão de mercado para SLA é 99,9% ("três noves"), e o site está dentro ou acima desse nível.</p>
    {% elif uptime.uptime_pct >= 99 %}
    <p>O uptime de <strong>{{ '%.2f'|format(uptime.uptime_pct) }}%</strong> está próximo do padrão aceitável para sites profissionais (SLA de mercado: 99,5%). Os {{ uptime.total_incidents }} incidentes totalizaram {{ (uptime.duration_stats.total_seconds / 3600)|round(1) }}h de indisponibilidade nos {{ uptime.date_range.days }} dias monitorados. Recomendamos acompanhamento contínuo e revisão de infraestrutura para elevar o índice acima de 99,9%.</p>
    {% else %}
    <p><strong>Atenção:</strong> O uptime de <strong>{{ '%.2f'|format(uptime.uptime_pct) }}%</strong> está abaixo do SLA padrão de mercado (99,5%). Os {{ uptime.total_incidents }} incidentes causaram {{ (uptime.duration_stats.total_seconds / 3600)|round(1) }}h de indisponibilidade acumulada. Recomendamos revisar a infraestrutura de hospedagem, configurar alertas de monitoramento e avaliar CDN com failover automático para mitigar quedas recorrentes.</p>
    {% endif %}
    {% set monitors = uptime.monitors %}
    {% if monitors %}
    <p style="margin-top:8px;font-size:11px;color:#64748b">Monitor(es) analisado(s): {% for m in monitors %}{{ m.name }} ({{ m.url }}){% if not loop.last %}, {% endif %}{% endfor %}</p>
    {% endif %}
  </div>
</div>
{% endif %}

<!-- ══════════════ 01 — PERFORMANCE ══════════════ -->
{% if perf %}
<div class="page-break"></div>
{% set perf_score = category_scores.get('Performance') %}
<div class="section-header">
  <div class="section-num">01</div>
  <div>
    <div class="section-title">Performance</div>
    <div class="section-source">Fonte: Auditoria de velocidade e carregamento</div>
  </div>
  {% if perf_score is not none %}
  <div class="section-score-badge badge-{{ get_grade(perf_score) }}">{{ perf_score|round|int }}/100</div>
  {% endif %}
</div>
<div class="content">
  {% set cwv = perf.get('core_web_vitals', {}) or {} %}
  {% if cwv %}
  <p class="h2-sub">Core Web Vitals (experiência real dos usuários)</p>
  <table>
    <tr><th>Métrica</th><th>Valor</th><th>Status</th><th>Referência</th></tr>
    {% if cwv.get('lcp') is not none %}
    <tr>
      <td class="td-metric">LCP — Largest Contentful Paint</td>
      <td class="td-value">{{ cwv.lcp }}s</td>
      <td><span class="chip {{ 'chip-ok' if cwv.lcp <= 2.5 else 'chip-warn' if cwv.lcp <= 4 else 'chip-err' }}">{{ 'Bom' if cwv.lcp <= 2.5 else 'Melhorar' if cwv.lcp <= 4 else 'Ruim' }}</span></td>
      <td class="td-obs">≤ 2,5s = Bom</td>
    </tr>
    {% endif %}
    {% if cwv.get('fid') is not none %}
    <tr>
      <td class="td-metric">FID / INP — Interatividade</td>
      <td class="td-value">{{ cwv.fid }}ms</td>
      <td><span class="chip {{ 'chip-ok' if cwv.fid <= 100 else 'chip-warn' if cwv.fid <= 300 else 'chip-err' }}">{{ 'Bom' if cwv.fid <= 100 else 'Melhorar' if cwv.fid <= 300 else 'Ruim' }}</span></td>
      <td class="td-obs">≤ 100ms = Bom</td>
    </tr>
    {% endif %}
    {% if cwv.get('cls') is not none %}
    <tr>
      <td class="td-metric">CLS — Estabilidade Visual</td>
      <td class="td-value">{{ cwv.cls }}</td>
      <td><span class="chip {{ 'chip-ok' if cwv.cls <= 0.1 else 'chip-warn' if cwv.cls <= 0.25 else 'chip-err' }}">{{ 'Bom' if cwv.cls <= 0.1 else 'Melhorar' if cwv.cls <= 0.25 else 'Ruim' }}</span></td>
      <td class="td-obs">≤ 0,1 = Bom</td>
    </tr>
    {% endif %}
    {% if cwv.get('fcp') is not none %}
    <tr>
      <td class="td-metric">FCP — First Contentful Paint</td>
      <td class="td-value">{{ cwv.fcp }}s</td>
      <td><span class="chip {{ 'chip-ok' if cwv.fcp <= 1.8 else 'chip-warn' if cwv.fcp <= 3 else 'chip-err' }}">{{ 'Bom' if cwv.fcp <= 1.8 else 'Melhorar' if cwv.fcp <= 3 else 'Ruim' }}</span></td>
      <td class="td-obs">≤ 1,8s = Bom</td>
    </tr>
    {% endif %}
    {% if cwv.get('ttfb') is not none %}
    <tr>
      <td class="td-metric">TTFB — Tempo do primeiro byte</td>
      <td class="td-value">{{ cwv.ttfb }}s</td>
      <td><span class="chip {{ 'chip-ok' if cwv.ttfb <= 0.8 else 'chip-warn' if cwv.ttfb <= 1.8 else 'chip-err' }}">{{ 'Bom' if cwv.ttfb <= 0.8 else 'Oportunidade' if cwv.ttfb <= 1.8 else 'Ruim' }}</span></td>
      <td class="td-obs">≤ 0,8s = Bom</td>
    </tr>
    {% endif %}
  </table>
  {% endif %}

  {% set opp = perf.get('opportunities', []) or [] %}
  {% if opp %}
  <p class="h2-sub">Principais oportunidades</p>
  <table>
    <tr><th>Oportunidade</th><th>Ganho estimado</th></tr>
    {% for o in opp[:6] %}
    <tr>
      <td>{{ o.get('title', o.get('id', '')) }}</td>
      <td class="td-obs">{{ o.get('display_value', '—') }}</td>
    </tr>
    {% endfor %}
  </table>
  {% endif %}

  <div class="reading-box">
    <div class="reading-title">📖 Leitura para o cliente</div>
    <p>O score de performance reflete a rapidez com que as páginas carregam e respondem para os visitantes. Scores abaixo de 70 — especialmente no mobile — costumam indicar excesso de JavaScript, imagens não otimizadas ou tempo de resposta elevado do servidor.</p>
    <p>Um site lento afeta diretamente a taxa de conversão e o posicionamento no Google: a partir de 2021, o Core Web Vitals passou a ser fator oficial de ranking. Corrigi-los melhora tanto a experiência do usuário quanto o SEO.</p>
    {% if perf_score is not none and perf_score < 70 %}
    <p><strong>Prioridade:</strong> Com score de {{ perf_score|round|int }}/100, há espaço relevante para melhorias. Os ganhos mais rápidos costumam ser: compressão e uso de formatos modernos de imagem (WebP/AVIF), redução de JavaScript desnecessário e ativação de cache no servidor/CDN.</p>
    {% endif %}
  </div>
</div>
{% endif %}

<!-- ══════════════ 02 — SEO ══════════════ -->
{% if seo %}
<div class="page-break"></div>
{% set seo_score = category_scores.get('SEO') %}
<div class="section-header">
  <div class="section-num">02</div>
  <div>
    <div class="section-title">SEO Técnico</div>
    <div class="section-source">Fonte: Crawl de {{ total_pages }} páginas rastreadas</div>
  </div>
  {% if seo_score is not none %}
  <div class="section-score-badge badge-{{ get_grade(seo_score) }}">{{ seo_score|round|int }}/100</div>
  {% endif %}
</div>
<div class="content">
  {% set hp = seo.get('homepage', {}) or {} %}
  {% set title_d = hp.get('title', {}) or {} %}
  {% set desc_d = hp.get('description', {}) or {} %}
  {% set canon = hp.get('canonical', {}) or {} %}
  {% set sitemap = seo.get('sitemap', {}) or {} %}
  {% set robots = seo.get('robots', {}) or {} %}
  {% set images = hp.get('images', {}) or {} %}

  <p class="h2-sub">Inventário do site</p>
  <table>
    <tr><th>Métrica</th><th>Valor</th><th>Observação</th></tr>
    <tr>
      <td class="td-metric">Páginas rastreadas</td>
      <td class="td-value">{{ total_pages }}</td>
      <td class="td-obs">Total de URLs encontradas no crawl</td>
    </tr>
    <tr>
      <td class="td-metric">Sitemap XML</td>
      <td class="td-value">{{ 'Encontrado' if sitemap.get('found') else 'Não encontrado' }}</td>
      <td class="td-obs">{% if sitemap.get('pages_count') %}{{ sitemap.pages_count }} URLs indexadas{% else %}Ajuda o Google a descobrir páginas{% endif %}</td>
    </tr>
    <tr>
      <td class="td-metric">Robots.txt</td>
      <td class="td-value">{{ 'Encontrado' if robots.get('found') else 'Não encontrado' }}</td>
      <td class="td-obs">{% if robots.get('blocks_googlebot') %}<span class="chip chip-err">Bloqueia Googlebot</span>{% else %}Googlebot permitido{% endif %}</td>
    </tr>
  </table>

  <p class="h2-sub">Análise da página principal (homepage)</p>
  <table>
    <tr><th>Elemento</th><th>Conteúdo / Status</th><th>Avaliação</th></tr>
    <tr>
      <td class="td-metric">Title Tag</td>
      <td>{{ title_d.get('value', '—') | truncate(60) }}</td>
      <td>
        {% if title_d.get('missing') %}<span class="chip chip-err">Ausente</span>
        {% elif title_d.get('too_short') %}<span class="chip chip-warn">Muito curto ({{ title_d.get('length', 0) }} chars)</span>
        {% elif title_d.get('too_long') %}<span class="chip chip-warn">Muito longo ({{ title_d.get('length', 0) }} chars)</span>
        {% else %}<span class="chip chip-ok">Ótimo ({{ title_d.get('length', 0) }} chars)</span>{% endif %}
      </td>
    </tr>
    <tr>
      <td class="td-metric">Meta Description</td>
      <td>{{ desc_d.get('value', '—') | truncate(80) if desc_d.get('value') else '—' }}</td>
      <td>
        {% if desc_d.get('missing') %}<span class="chip chip-err">Ausente</span>
        {% elif desc_d.get('too_short') %}<span class="chip chip-warn">Muito curta ({{ desc_d.get('length', 0) }} chars)</span>
        {% elif desc_d.get('too_long') %}<span class="chip chip-warn">Muito longa ({{ desc_d.get('length', 0) }} chars)</span>
        {% else %}<span class="chip chip-ok">Ótima ({{ desc_d.get('length', 0) }} chars)</span>{% endif %}
      </td>
    </tr>
    <tr>
      <td class="td-metric">Canonical Tag</td>
      <td>{{ canon.get('url', '—') | truncate(60) if canon.get('url') else ('Presente' if canon.get('present') else '—') }}</td>
      <td>{% if canon.get('present') or canon.get('url') %}<span class="chip chip-ok">Presente</span>{% else %}<span class="chip chip-warn">Ausente</span>{% endif %}</td>
    </tr>
    <tr>
      <td class="td-metric">Imagens sem atributo ALT</td>
      <td class="td-value">{{ images.get('without_alt', 0) }} de {{ images.get('total', 0) }}</td>
      <td>{% if (images.get('without_alt', 0) or 0) == 0 %}<span class="chip chip-ok">Todas com ALT</span>{% elif (images.get('without_alt', 0) or 0) <= 3 %}<span class="chip chip-warn">Poucos sem ALT</span>{% else %}<span class="chip chip-err">Corrigir ALTs</span>{% endif %}</td>
    </tr>
    {% set og = hp.get('open_graph', {}) or {} %}
    {% set schema = hp.get('schema_org', {}) or {} %}
    <tr>
      <td class="td-metric">Open Graph (redes sociais)</td>
      <td>{{ 'Configurado' if og.get('present') else 'Não encontrado' }}</td>
      <td>{% if og.get('present') %}<span class="chip chip-ok">OK</span>{% else %}<span class="chip chip-warn">Recomendado</span>{% endif %}</td>
    </tr>
    <tr>
      <td class="td-metric">Schema.org / JSON-LD</td>
      <td>{{ og.get('types', [schema.get('type', '')])|join(', ') if schema.get('present') else 'Não encontrado' }}</td>
      <td>{% if schema.get('present') %}<span class="chip chip-ok">Presente</span>{% else %}<span class="chip chip-info">Opcional</span>{% endif %}</td>
    </tr>
  </table>

  {% set issues_seo = issues | selectattr('category', 'equalto', 'seo') | list %}
  {% if issues_seo %}
  <p class="h2-sub">Problemas SEO detectados ({{ issues_seo | length }})</p>
  <table>
    <tr><th>Problema</th><th>Prioridade</th><th>Como resolver</th></tr>
    {% for iss in issues_seo %}
    <tr>
      <td><strong>{{ iss.title }}</strong>{% if iss.description %}<br><span style="color:#64748b;font-size:11px">{{ iss.description | truncate(100) }}</span>{% endif %}</td>
      <td><span class="chip chip-{{ 'err' if iss.severity in ('critical','high') else 'warn' if iss.severity == 'medium' else 'info' }}">{{ iss.severity }}</span></td>
      <td class="td-obs">{{ iss.how_to_fix | truncate(120) if iss.how_to_fix else '—' }}</td>
    </tr>
    {% endfor %}
  </table>
  {% endif %}

  <div class="reading-box">
    <div class="reading-title">📖 Leitura para o cliente</div>
    <p>O SEO técnico garante que os mecanismos de busca (Google, Bing) consigam encontrar, interpretar e indexar corretamente as páginas do site. Problemas como falta de title tag, meta description ausente ou canonical incorreto reduzem o controle sobre como o site aparece nos resultados de busca.</p>
    {% if desc_d.get('missing') %}
    <p><strong>Ponto crítico:</strong> A meta description está ausente na homepage. Isso significa que o Google escolhe automaticamente o texto que aparece nos resultados — o que costuma resultar em trechos pouco atrativos e menor taxa de cliques.</p>
    {% endif %}
    {% if not sitemap.get('found') %}
    <p><strong>Atenção:</strong> Não foi detectado um Sitemap XML. Esse arquivo ajuda o Google a descobrir todas as páginas do site de forma eficiente, especialmente em sites com muitas URLs.</p>
    {% endif %}
    <p>O score de SEO reflete os elementos técnicos rastreáveis. Conteúdo, autoridade de domínio e experiência do usuário também influenciam o posicionamento, mas requerem análise complementar (Search Console, Analytics).</p>
  </div>
</div>
{% endif %}

<!-- ══════════════ 03 — ACESSIBILIDADE ══════════════ -->
{% if access %}
<div class="page-break"></div>
{% set acc_score = category_scores.get('Acessibilidade') %}
<div class="section-header">
  <div class="section-num">03</div>
  <div>
    <div class="section-title">Acessibilidade</div>
    <div class="section-source">Fonte: Análise WCAG 2.1 — página principal</div>
  </div>
  {% if acc_score is not none %}
  <div class="section-score-badge badge-{{ get_grade(acc_score) }}">{{ acc_score|round|int }}/100</div>
  {% endif %}
</div>
<div class="content">
  <p class="h2-sub">Resumo dos achados</p>
  <table>
    <tr><th>Critério WCAG 2.1</th><th>Resultado</th><th>Impacto</th></tr>
    <tr>
      <td class="td-metric">Idioma declarado (lang)</td>
      <td>{% if access.get('has_lang') %}<span class="chip chip-ok">✓ Presente</span>{% else %}<span class="chip chip-err">✗ Ausente</span>{% endif %}</td>
      <td class="td-obs">Leitores de tela precisam do idioma para pronúncia correta</td>
    </tr>
    <tr>
      <td class="td-metric">Landmark &lt;main&gt;</td>
      <td>{% if access.get('has_main_landmark') %}<span class="chip chip-ok">✓ Presente</span>{% else %}<span class="chip chip-warn">✗ Ausente</span>{% endif %}</td>
      <td class="td-obs">Facilita navegação por teclado e tecnologias assistivas</td>
    </tr>
    <tr>
      <td class="td-metric">Skip link (pular navegação)</td>
      <td>{% if access.get('has_skip_link') %}<span class="chip chip-ok">✓ Presente</span>{% else %}<span class="chip chip-warn">✗ Ausente</span>{% endif %}</td>
      <td class="td-obs">Usuários de teclado pulam menus repetitivos</td>
    </tr>
    <tr>
      <td class="td-metric">Imagens sem atributo ALT</td>
      <td>
        {% set no_alt = access.get('images_no_alt', 0) or 0 %}
        {% if no_alt == 0 %}<span class="chip chip-ok">✓ Todas com ALT</span>{% else %}<span class="chip chip-err">{{ no_alt }} sem ALT</span>{% endif %}
      </td>
      <td class="td-obs">Leitores de tela não conseguem descrever imagens sem ALT</td>
    </tr>
    <tr>
      <td class="td-metric">Inputs sem label</td>
      <td>
        {% set no_lbl = access.get('inputs_no_label', 0) or 0 %}
        {% if no_lbl == 0 %}<span class="chip chip-ok">✓ Todos com label</span>{% else %}<span class="chip chip-err">{{ no_lbl }} sem label</span>{% endif %}
      </td>
      <td class="td-obs">Formulários inacessíveis excluem usuários com deficiência</td>
    </tr>
    <tr>
      <td class="td-metric">Botões sem texto</td>
      <td>
        {% set no_btn = access.get('buttons_no_text', 0) or 0 %}
        {% if no_btn == 0 %}<span class="chip chip-ok">✓ Todos com texto</span>{% else %}<span class="chip chip-err">{{ no_btn }} sem texto</span>{% endif %}
      </td>
      <td class="td-obs">Botões sem nome são inoperáveis por voz ou teclado</td>
    </tr>
    <tr>
      <td class="td-metric">Links sem texto descritivo</td>
      <td>
        {% set no_lnk = access.get('links_no_text', 0) or 0 %}
        {% if no_lnk == 0 %}<span class="chip chip-ok">✓ Todos com texto</span>{% else %}<span class="chip chip-warn">{{ no_lnk }} sem texto</span>{% endif %}
      </td>
      <td class="td-obs">"Clique aqui" não tem significado fora de contexto</td>
    </tr>
  </table>

  {% set aria_issues = access.get('aria_issues', []) or [] %}
  {% if aria_issues %}
  <p class="h2-sub">Problemas ARIA detectados</p>
  <ul class="bullets">
    {% for a in aria_issues %}
    <li>{{ a }}</li>
    {% endfor %}
  </ul>
  {% endif %}

  <div class="reading-box">
    <div class="reading-title">📖 Leitura para o cliente</div>
    <p>Acessibilidade não é apenas uma questão legal — é uma oportunidade de alcançar mais pessoas. No Brasil, cerca de 18 milhões de pessoas têm alguma deficiência visual, auditiva ou motora. Sites inacessíveis excluem esse público e podem gerar passivos jurídicos (NBR 9050, Lei Brasileira de Inclusão).</p>
    {% if acc_score is not none and acc_score >= 80 %}
    <p><strong>Resultado positivo:</strong> O score de {{ acc_score|round|int }}/100 indica boa acessibilidade na análise estática. Os pontos indicados acima são melhorias incrementais para atingir conformidade mais completa com WCAG 2.1 nível AA.</p>
    {% else %}
    <p><strong>Atenção recomendada:</strong> Há problemas que afetam usuários com leitores de tela ou que navegam por teclado. Corrigir os itens marcados em vermelho é o caminho mais rápido para melhorar a inclusão digital do site.</p>
    {% endif %}
  </div>
</div>
{% endif %}

<!-- ══════════════ 04 — SEGURANÇA ══════════════ -->
{% if sec %}
<div class="page-break"></div>
{% set sec_score = category_scores.get('Segurança') %}
<div class="section-header">
  <div class="section-num">04</div>
  <div>
    <div class="section-title">Segurança</div>
    <div class="section-source">Fonte: Análise de cabeçalhos HTTP e configurações de segurança</div>
  </div>
  {% if sec_score is not none %}
  <div class="section-score-badge badge-{{ get_grade(sec_score) }}">{{ sec_score|round|int }}/100</div>
  {% endif %}
</div>
<div class="content">
  {% set headers = sec.get('headers', {}) or {} %}
  {% if headers %}
  <p class="h2-sub">Cabeçalhos de segurança HTTP</p>
  <table>
    <tr><th>Cabeçalho</th><th>Status</th><th>O que protege</th></tr>
    {% for hname, hval in headers.items() %}
    <tr>
      <td class="td-metric">{{ hname }}</td>
      <td>{% if hval %}<span class="chip chip-ok">✓ Configurado</span>{% else %}<span class="chip chip-warn">✗ Ausente</span>{% endif %}</td>
      <td class="td-obs">
        {% if 'hsts' in hname.lower() %}Força conexão HTTPS, evita downgrade para HTTP
        {% elif 'csp' in hname.lower() %}Previne XSS e injeção de conteúdo malicioso
        {% elif 'frame' in hname.lower() %}Bloqueia clickjacking (carregamento em iframe)
        {% elif 'content-type' in hname.lower() %}Evita interpretação errada de MIME types
        {% elif 'referrer' in hname.lower() %}Controla informações enviadas em links externos
        {% else %}Proteção de segurança HTTP{% endif %}
      </td>
    </tr>
    {% endfor %}
  </table>
  {% endif %}

  {% set issues_sec = issues | selectattr('category', 'equalto', 'security') | list %}
  {% if issues_sec %}
  <p class="h2-sub">Problemas de segurança detectados</p>
  <table>
    <tr><th>Problema</th><th>Severidade</th><th>Recomendação</th></tr>
    {% for iss in issues_sec %}
    <tr>
      <td><strong>{{ iss.title }}</strong>{% if iss.description %}<br><span style="color:#64748b;font-size:11px">{{ iss.description | truncate(100) }}</span>{% endif %}</td>
      <td><span class="chip chip-{{ 'err' if iss.severity in ('critical','high') else 'warn' }}">{{ iss.severity }}</span></td>
      <td class="td-obs">{{ iss.how_to_fix | truncate(120) if iss.how_to_fix else '—' }}</td>
    </tr>
    {% endfor %}
  </table>
  {% endif %}

  <p class="h2-sub">Boas práticas recomendadas</p>
  <ul class="bullets">
    <li><strong>HSTS (HTTP Strict Transport Security):</strong> Instrui navegadores a sempre usar HTTPS, mesmo que o usuário tente acessar via HTTP.</li>
    <li><strong>CSP (Content Security Policy):</strong> Limita de onde scripts e recursos podem ser carregados, mitigando ataques XSS.</li>
    <li><strong>X-Frame-Options / frame-ancestors:</strong> Impede que o site seja incorporado em iframes de terceiros (clickjacking).</li>
    <li><strong>Trusted Types:</strong> Proteção adicional contra injeção de DOM em aplicações JavaScript modernas.</li>
  </ul>

  <div class="reading-box">
    <div class="reading-title">📖 Leitura para o cliente</div>
    <p>Cabeçalhos de segurança HTTP são configurações do servidor web (ou CDN) que instruem o navegador do visitante sobre como se comportar. A maioria não exige mudança no código da aplicação — é configuração de infraestrutura (Nginx, Apache, Cloudflare, etc.).</p>
    {% if sec_score is not none and sec_score < 70 %}
    <p><strong>Score de {{ sec_score|round|int }}/100:</strong> Há espaço relevante para fortalecer as proteções. As recomendações acima podem ser implementadas pelo time de infraestrutura sem impacto no funcionamento do site para usuários comuns.</p>
    {% else %}
    <p>O baseline de segurança está adequado. As recomendações acima são melhorias adicionais (hardening) para elevar ainda mais a proteção, especialmente contra ataques via navegador (XSS, clickjacking).</p>
    {% endif %}
  </div>
</div>
{% endif %}

<!-- ══════════════ 05 — TODOS OS PROBLEMAS ══════════════ -->
{% if issues %}
<div class="page-break"></div>
<div class="section-header">
  <div class="section-num">05</div>
  <div>
    <div class="section-title">Problemas Detectados</div>
    <div class="section-source">Total: {{ issues|length }} problema(s) — ordenados por prioridade</div>
  </div>
</div>
<div class="content">
  {% set critical_issues = issues | selectattr('severity', 'equalto', 'critical') | list %}
  {% set high_issues = issues | selectattr('severity', 'equalto', 'high') | list %}
  {% set medium_issues = issues | selectattr('severity', 'equalto', 'medium') | list %}
  {% set low_issues = issues | selectattr('severity', 'equalto', 'low') | list %}

  {% for group_name, group_issues, group_color in [
      ('Críticos', critical_issues, '#dc2626'),
      ('Alta Prioridade', high_issues, '#ea580c'),
      ('Média Prioridade', medium_issues, '#d97706'),
      ('Baixa Prioridade', low_issues, '#65a30d')
  ] %}
  {% if group_issues %}
  <p class="h2-sub" style="color:{{ group_color }}">{{ group_name }} ({{ group_issues|length }})</p>
  {% for issue in group_issues %}
  <div class="issue-item {{ issue.severity }}">
    <div class="issue-meta">
      <span class="chip chip-{{ 'err' if issue.severity in ('critical','high') else 'warn' if issue.severity == 'medium' else 'info' }}">{{ issue.severity }}</span>
      <span class="chip chip-info">{{ issue.category }}</span>
      {% if issue.affected_count %}<span style="font-size:11px;color:#64748b">{{ issue.affected_count }} ocorrência(s)</span>{% endif %}
    </div>
    <div class="issue-title">{{ issue.title }}</div>
    {% if issue.description %}<div class="issue-desc">{{ issue.description }}</div>{% endif %}
    {% if issue.how_to_fix %}<div class="issue-fix">✅ <strong>Como corrigir:</strong> {{ issue.how_to_fix }}</div>{% endif %}
  </div>
  {% endfor %}
  {% endif %}
  {% endfor %}
</div>
{% endif %}

<!-- ══════════════ 06 — PRÓXIMAS ETAPAS ══════════════ -->
<div class="page-break"></div>
<div class="section-header">
  <div class="section-num">06</div>
  <div>
    <div class="section-title">Próximas Etapas Recomendadas</div>
    <div class="section-source">Plano de ação priorizado</div>
  </div>
</div>
<div class="content">
  <p class="h2-sub">Curto prazo — Ganhos rápidos (1–2 semanas)</p>
  <table>
    <tr><th>#</th><th>Ação</th><th>Impacto</th><th>Área</th></tr>
    {% set action_count = namespace(v=0) %}
    {% if issues_critical > 0 %}{% set action_count.v = action_count.v + 1 %}
    <tr><td>{{ action_count.v }}</td><td>Resolver os {{ issues_critical }} problema(s) crítico(s) listados na seção 05</td><td><span class="chip chip-err">Alto</span></td><td>Geral</td></tr>
    {% endif %}
    {% if seo %}
      {% set desc_d2 = (seo.get('homepage', {}) or {}).get('description', {}) or {} %}
      {% if desc_d2.get('missing') %}{% set action_count.v = action_count.v + 1 %}
      <tr><td>{{ action_count.v }}</td><td>Adicionar meta description na homepage e páginas principais</td><td><span class="chip chip-err">Alto</span></td><td>SEO</td></tr>
      {% endif %}
      {% set sitemap2 = seo.get('sitemap', {}) or {} %}
      {% if not sitemap2.get('found') %}{% set action_count.v = action_count.v + 1 %}
      <tr><td>{{ action_count.v }}</td><td>Criar e submeter Sitemap XML ao Google Search Console</td><td><span class="chip chip-warn">Médio</span></td><td>SEO</td></tr>
      {% endif %}
    {% endif %}
    {% if access %}
      {% set no_alt2 = access.get('images_no_alt', 0) or 0 %}
      {% if no_alt2 > 0 %}{% set action_count.v = action_count.v + 1 %}
      <tr><td>{{ action_count.v }}</td><td>Adicionar atributo ALT nas {{ no_alt2 }} imagem(ns) sem descrição</td><td><span class="chip chip-warn">Médio</span></td><td>Acessibilidade / SEO</td></tr>
      {% endif %}
    {% endif %}
    {% if action_count.v == 0 %}
    <tr><td>1</td><td>Revisar e corrigir os problemas de alta prioridade listados na seção 05</td><td><span class="chip chip-warn">Médio</span></td><td>Geral</td></tr>
    {% endif %}
  </table>

  <p class="h2-sub">Médio prazo — Consolidação (1–2 meses)</p>
  <ul class="bullets">
    <li>Implementar cabeçalhos de segurança HTTP (HSTS, CSP, X-Frame-Options) via servidor/CDN</li>
    <li>Otimizar performance mobile: compressão de imagens, lazy loading, redução de JavaScript não crítico</li>
    <li>Revisar títulos duplicados e adicionar meta descriptions em todas as páginas indexáveis</li>
    <li>Implementar Schema.org nas páginas principais para rich results no Google</li>
    <li>Configurar Open Graph em todas as páginas para melhor aparência ao compartilhar em redes sociais</li>
  </ul>

  <p class="h2-sub">Longo prazo — Monitoramento contínuo</p>
  <ul class="bullets">
    <li>Configurar Google Search Console e Google Analytics 4 para acompanhar tráfego orgânico real</li>
    <li>Monitorar Core Web Vitals mensalmente via PageSpeed Insights ou Search Console</li>
    <li>Repetir a auditoria técnica a cada 2–3 meses para detectar regressões</li>
    <li>Acompanhar posicionamento das palavras-chave estratégicas</li>
  </ul>

  <div class="reading-box">
    <div class="reading-title">📖 Observação metodológica</div>
    <p>Esta auditoria foi realizada por análise automatizada de HTML, CSS, JavaScript e cabeçalhos HTTP. Dados de tráfego real, conversões e comportamento do usuário requerem integração com ferramentas de analytics (GA4, Search Console). Os scores refletem a situação técnica no momento da coleta e podem variar entre execuções.</p>
  </div>
</div>

<div class="footer">
  Relatório gerado por <strong>SiteAudit Pro</strong> · {{ url }} · {{ date }}<br>
  Os dados refletem a análise técnica automatizada na data de coleta. Consulte Google Search Console e Analytics para dados primários de tráfego.
</div>
</div><!-- /container -->
</body>
</html>"""


MARKDOWN_TEMPLATE = """# Relatório de Auditoria Técnica
**URL:** {{ url }}
**Data:** {{ date }}
**Score Geral:** {{ overall_score|round|int }}/100

---

## Scores por Categoria

| Categoria | Score | Classificação |
|-----------|-------|---------------|
{% for cat, score in category_scores.items() if score is not none %}| {{ cat }} | {{ score|round|int }} | {{ get_grade(score) }} |
{% endfor %}

---

## Resumo

- **Páginas rastreadas:** {{ total_pages }}
- **Problemas encontrados:** {{ total_issues }}
- **Críticos:** {{ issues_critical }}
- **Altos:** {{ issues_high }}
- **Médios:** {{ issues_medium }}
- **Baixos:** {{ issues_low }}

---

## Problemas Encontrados

{% for issue in issues %}### {{ loop.index }}. {{ issue.title }}
**Severidade:** `{{ issue.severity }}` | **Categoria:** `{{ issue.category }}`
{% if issue.description %}
{{ issue.description }}
{% endif %}
{% if issue.how_to_fix %}
**Como corrigir:** {{ issue.how_to_fix }}
{% endif %}
{% if issue.doc_url %}
**Documentação:** {{ issue.doc_url }}
{% endif %}

---
{% endfor %}

*Relatório gerado pelo SiteAudit Pro*
"""


def score_color(score: float) -> str:
    if score >= 90:
        return "#22c55e"
    elif score >= 70:
        return "#f59e0b"
    elif score >= 50:
        return "#f97316"
    return "#ef4444"


def get_grade(score: float) -> str:
    if score is None:
        return "—"
    if score >= 90:
        return "A"
    elif score >= 80:
        return "B"
    elif score >= 70:
        return "C"
    elif score >= 60:
        return "D"
    return "F"


class AuditExporter:
    def __init__(self, audit):
        self.audit = audit

    async def export(self, format: str) -> tuple[bytes, str, str]:
        """Returns (content_bytes, content_type, filename)."""
        domain = self.audit.domain
        date_str = datetime.utcnow().strftime("%Y%m%d_%H%M")
        filename_base = f"audit_{domain}_{date_str}"

        if format == "json":
            return self._export_json(), "application/json", f"{filename_base}.json"
        elif format == "csv":
            return self._export_csv(), "text/csv; charset=utf-8", f"{filename_base}.csv"
        elif format == "html":
            return self._export_html(), "text/html; charset=utf-8", f"{filename_base}.html"
        elif format == "markdown":
            return self._export_markdown(), "text/markdown; charset=utf-8", f"{filename_base}.md"
        elif format == "xlsx":
            return await self._export_xlsx(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", f"{filename_base}.xlsx"
        elif format == "pdf":
            return await self._export_pdf(), "application/pdf", f"{filename_base}.pdf"
        elif format == "docx":
            return await self._export_docx(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document", f"{filename_base}.docx"
        else:
            raise ValueError(f"Formato não suportado: {format}")

    def _get_template_data(self) -> dict:
        audit = self.audit
        issues = self._get_issues_list()
        perf = audit.performance_result or {}
        seo = audit.seo_result or {}
        access = audit.accessibility_result or {}
        sec = audit.security_result or {}
        uptime = getattr(audit, "uptime_result", None) or {}
        return {
            "url": audit.url,
            "domain": audit.domain,
            "date": datetime.utcnow().strftime("%d/%m/%Y %H:%M"),
            "overall_score": audit.score_overall or 0,
            "grade": get_grade(audit.score_overall or 0),
            "category_scores": {
                "SEO": audit.score_seo,
                "Performance": audit.score_performance,
                "Segurança": audit.score_security,
                "Acessibilidade": audit.score_accessibility,
                "HTML": audit.score_html,
                "CSS": audit.score_css,
                "JavaScript": audit.score_javascript,
            },
            "total_pages": audit.total_pages or 0,
            "total_issues": audit.total_issues or 0,
            "issues_critical": audit.issues_critical or 0,
            "issues_high": audit.issues_high or 0,
            "issues_medium": audit.issues_medium or 0,
            "issues_low": audit.issues_low or 0,
            "duration": round(audit.duration_seconds or 0),
            "issues": issues,
            "perf": perf if perf else None,
            "seo": seo if seo else None,
            "access": access if access else None,
            "sec": sec if sec else None,
            "uptime": uptime if uptime else None,
            "get_grade": get_grade,
        }

    def _get_issues_list(self) -> list:
        if hasattr(self.audit, "issues") and self.audit.issues:
            return sorted([
                {
                    "code": i.code,
                    "title": i.title,
                    "severity": i.severity.value if hasattr(i.severity, "value") else i.severity,
                    "category": i.category.value if hasattr(i.category, "value") else i.category,
                    "description": i.description or "",
                    "how_to_fix": i.how_to_fix or "",
                    "doc_url": i.doc_url or "",
                    "affected_count": i.affected_count,
                }
                for i in self.audit.issues
            ], key=lambda x: {"critical": 0, "high": 1, "medium": 2, "low": 3}.get(x["severity"], 4))
        return []

    def _export_json(self) -> bytes:
        data = {
            "audit_id": self.audit.id,
            "url": self.audit.url,
            "domain": self.audit.domain,
            "status": self.audit.status.value,
            "created_at": self.audit.created_at.isoformat() if self.audit.created_at else "",
            "completed_at": self.audit.completed_at.isoformat() if self.audit.completed_at else "",
            "duration_seconds": self.audit.duration_seconds,
            "scores": {
                "overall": self.audit.score_overall,
                "seo": self.audit.score_seo,
                "performance": self.audit.score_performance,
                "security": self.audit.score_security,
                "accessibility": self.audit.score_accessibility,
                "html": self.audit.score_html,
                "css": self.audit.score_css,
                "javascript": self.audit.score_javascript,
                "best_practices": self.audit.score_best_practices,
                "infrastructure": self.audit.score_infrastructure,
            },
            "stats": {
                "total_pages": self.audit.total_pages,
                "total_issues": self.audit.total_issues,
                "issues_critical": self.audit.issues_critical,
                "issues_high": self.audit.issues_high,
                "issues_medium": self.audit.issues_medium,
                "issues_low": self.audit.issues_low,
            },
            "issues": self._get_issues_list(),
            "results": {
                "crawler": self.audit.crawler_result,
                "seo": self.audit.seo_result,
                "performance": self.audit.performance_result,
                "security": self.audit.security_result,
                "technologies": self.audit.technologies_result,
                "ai_summary": self.audit.ai_summary,
            },
        }
        return json.dumps(data, ensure_ascii=False, indent=2, default=str).encode("utf-8")

    def _export_csv(self) -> bytes:
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Código", "Título", "Severidade", "Categoria", "Descrição", "Como Corrigir", "Documentação"])
        for issue in self._get_issues_list():
            writer.writerow([
                issue.get("code", ""),
                issue.get("title", ""),
                issue.get("severity", ""),
                issue.get("category", ""),
                issue.get("description", ""),
                issue.get("how_to_fix", ""),
                issue.get("doc_url", ""),
            ])
        return output.getvalue().encode("utf-8-sig")

    def _export_html(self) -> bytes:
        env = Environment(loader=BaseLoader())
        env.globals["score_color"] = score_color
        env.globals["get_grade"] = get_grade
        template = env.from_string(HTML_TEMPLATE)
        data = self._get_template_data()
        return template.render(**data).encode("utf-8")

    def _export_markdown(self) -> bytes:
        env = Environment(loader=BaseLoader())
        env.globals["get_grade"] = get_grade
        template = env.from_string(MARKDOWN_TEMPLATE)
        data = self._get_template_data()
        return template.render(**data).encode("utf-8")

    async def _export_xlsx(self) -> bytes:
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
            from openpyxl.utils import get_column_letter
        except ImportError:
            return b"openpyxl not installed"

        wb = Workbook()

        ws_summary = wb.active
        ws_summary.title = "Resumo"

        header_font = Font(bold=True, color="FFFFFF", size=12)
        header_fill = PatternFill(start_color="1e3a5f", end_color="1e3a5f", fill_type="solid")

        ws_summary["A1"] = "SiteAudit Pro — Relatório de Auditoria"
        ws_summary["A1"].font = Font(bold=True, size=16)
        ws_summary["A2"] = f"URL: {self.audit.url}"
        ws_summary["A3"] = f"Data: {datetime.utcnow().strftime('%d/%m/%Y %H:%M')}"
        ws_summary["A4"] = f"Score Geral: {round(self.audit.score_overall or 0)}/100 — {get_grade(self.audit.score_overall or 0)}"

        ws_summary.append([])
        ws_summary.append(["Categoria", "Score", "Classificação"])
        for cell in ws_summary[ws_summary.max_row]:
            cell.font = header_font
            cell.fill = header_fill

        scores_map = [
            ("SEO", self.audit.score_seo),
            ("Performance", self.audit.score_performance),
            ("Segurança", self.audit.score_security),
            ("Acessibilidade", self.audit.score_accessibility),
            ("HTML", self.audit.score_html),
            ("CSS", self.audit.score_css),
            ("JavaScript", self.audit.score_javascript),
            ("Boas Práticas", self.audit.score_best_practices),
        ]
        for cat, score in scores_map:
            if score is not None:
                ws_summary.append([cat, round(score), get_grade(score)])

        ws_issues = wb.create_sheet("Problemas")
        headers = ["Código", "Título", "Severidade", "Categoria", "Descrição", "Como Corrigir", "Documentação"]
        ws_issues.append(headers)
        for cell in ws_issues[1]:
            cell.font = header_font
            cell.fill = header_fill

        severity_colors = {
            "critical": "FEE2E2",
            "high": "FFEDD5",
            "medium": "FEF3C7",
            "low": "ECFCCB",
        }
        for issue in self._get_issues_list():
            row = [
                issue.get("code", ""),
                issue.get("title", ""),
                issue.get("severity", ""),
                issue.get("category", ""),
                issue.get("description", "")[:500],
                issue.get("how_to_fix", "")[:500],
                issue.get("doc_url", ""),
            ]
            ws_issues.append(row)
            color = severity_colors.get(issue.get("severity", ""), "FFFFFF")
            for cell in ws_issues[ws_issues.max_row]:
                cell.fill = PatternFill(start_color=color, end_color=color, fill_type="solid")

        for ws in [ws_summary, ws_issues]:
            for col in ws.columns:
                max_len = max((len(str(cell.value or "")) for cell in col), default=0)
                ws.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + 4, 60)

        output = io.BytesIO()
        wb.save(output)
        return output.getvalue()

    async def _export_pdf(self) -> bytes:
        import asyncio
        from concurrent.futures import ThreadPoolExecutor

        html_content = self._export_html().decode("utf-8")

        def _render_pdf_sync() -> bytes:
            import sys
            import asyncio as _asyncio
            if sys.platform == "win32":
                _asyncio.set_event_loop_policy(_asyncio.WindowsProactorEventLoopPolicy())
                _asyncio.set_event_loop(_asyncio.ProactorEventLoop())
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page()
                page.set_content(html_content, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(1500)
                pdf = page.pdf(
                    format="A4",
                    margin={"top": "12mm", "right": "12mm", "bottom": "12mm", "left": "12mm"},
                    print_background=True,
                    display_header_footer=False,
                )
                browser.close()
                return pdf

        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor(max_workers=1) as pool:
            pdf_bytes = await loop.run_in_executor(pool, _render_pdf_sync)
        return pdf_bytes

    async def _export_docx(self) -> bytes:
        try:
            from docx import Document
            from docx.shared import Inches, Pt, RGBColor
            from docx.enum.text import WD_ALIGN_PARAGRAPH
        except ImportError:
            return b"python-docx not installed"

        doc = Document()

        title = doc.add_heading("Relatório de Auditoria Técnica", 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        doc.add_paragraph(f"URL: {self.audit.url}")
        doc.add_paragraph(f"Domínio: {self.audit.domain}")
        doc.add_paragraph(f"Data: {datetime.utcnow().strftime('%d/%m/%Y %H:%M')}")
        doc.add_paragraph(f"Score Geral: {round(self.audit.score_overall or 0)}/100 — {get_grade(self.audit.score_overall or 0)}")

        doc.add_heading("Scores por Categoria", level=1)
        table = doc.add_table(rows=1, cols=3)
        table.style = "Table Grid"
        hdr = table.rows[0].cells
        hdr[0].text = "Categoria"
        hdr[1].text = "Score"
        hdr[2].text = "Classificação"

        scores_map = [
            ("SEO", self.audit.score_seo),
            ("Performance", self.audit.score_performance),
            ("Segurança", self.audit.score_security),
            ("Acessibilidade", self.audit.score_accessibility),
            ("HTML", self.audit.score_html),
            ("CSS", self.audit.score_css),
            ("JavaScript", self.audit.score_javascript),
        ]
        for cat, score in scores_map:
            if score is not None:
                row = table.add_row().cells
                row[0].text = cat
                row[1].text = str(round(score))
                row[2].text = get_grade(score)

        doc.add_heading("Resumo Estatístico", level=1)
        doc.add_paragraph(f"Páginas rastreadas: {self.audit.total_pages or 0}")
        doc.add_paragraph(f"Total de problemas: {self.audit.total_issues or 0}")
        doc.add_paragraph(f"Críticos: {self.audit.issues_critical or 0}")
        doc.add_paragraph(f"Alta prioridade: {self.audit.issues_high or 0}")
        doc.add_paragraph(f"Média prioridade: {self.audit.issues_medium or 0}")
        doc.add_paragraph(f"Baixa prioridade: {self.audit.issues_low or 0}")

        doc.add_heading("Problemas Encontrados", level=1)
        issues = self._get_issues_list()
        for i, issue in enumerate(issues[:50], 1):
            doc.add_heading(f"{i}. {issue['title']}", level=2)
            doc.add_paragraph(f"Severidade: {issue['severity']} | Categoria: {issue['category']}")
            if issue.get("description"):
                doc.add_paragraph(issue["description"])
            if issue.get("how_to_fix"):
                p = doc.add_paragraph()
                p.add_run("Como corrigir: ").bold = True
                p.add_run(issue["how_to_fix"])

        doc.add_paragraph("\n\nRelatório gerado pelo SiteAudit Pro")

        output = io.BytesIO()
        doc.save(output)
        return output.getvalue()
