"""
Módulo UptimeRobot — Parsing e análise de CSV de incidentes exportado do UptimeRobot.

Formato esperado:
  start date-time,end date-time,reason,duration,duration (seconds),monitor URL,monitor name,region
"""
import csv
import io
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone


_DT_FORMATS = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M"]


def _parse_dt(value: str) -> datetime | None:
    value = value.strip()
    for fmt in _DT_FORMATS:
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def _fmt_hour(h: int) -> str:
    return f"{h:02d}:00 – {h:02d}:59 UTC"


def parse_uptime_csv(content: bytes) -> dict:
    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))

    rows = []
    for row in reader:
        start_raw = row.get("start date-time", "").strip()
        end_raw = row.get("end date-time", "").strip()
        reason = row.get("reason", "").strip() or "Desconhecido"
        try:
            dur_sec = int(float(row.get("duration (seconds)", 0) or 0))
        except (ValueError, TypeError):
            dur_sec = 0
        monitor_url = row.get("monitor URL", "").strip()
        monitor_name = row.get("monitor name", "").strip()

        start_dt = _parse_dt(start_raw)
        if start_dt is None:
            continue

        rows.append({
            "start": start_dt,
            "end": _parse_dt(end_raw),
            "reason": reason,
            "duration_seconds": dur_sec,
            "monitor_url": monitor_url,
            "monitor_name": monitor_name,
        })

    if not rows:
        return {"error": "Nenhum dado válido encontrado no CSV"}

    # Date range
    all_starts = [r["start"] for r in rows]
    min_dt = min(all_starts)
    max_dt = max(all_starts)
    covered_days = max((max_dt - min_dt).days + 1, 1)

    # Causes
    causes: Counter = Counter(r["reason"] for r in rows)

    # Duration stats
    durations = [r["duration_seconds"] for r in rows if r["duration_seconds"] > 0]
    if durations:
        sorted_d = sorted(durations)
        n = len(sorted_d)
        avg_sec = sum(sorted_d) / n
        median_sec = sorted_d[n // 2] if n % 2 else (sorted_d[n // 2 - 1] + sorted_d[n // 2]) / 2
        p95_idx = max(0, int(n * 0.95) - 1)
        p95_sec = sorted_d[p95_idx]
        total_sec = sum(sorted_d)
        min_sec = sorted_d[0]
        max_sec = sorted_d[-1]
    else:
        avg_sec = median_sec = p95_sec = total_sec = min_sec = max_sec = 0

    # Peak days (top 5)
    day_counts: Counter = Counter(r["start"].strftime("%Y-%m-%d") for r in rows)
    peak_days = [{"date": d, "count": c} for d, c in day_counts.most_common(5)]

    # Peak hours (top 5)
    hour_counts: Counter = Counter(r["start"].hour for r in rows)
    peak_hours = [
        {"hour": h, "label": _fmt_hour(h), "count": c}
        for h, c in hour_counts.most_common(5)
    ]

    # Monitors
    seen_monitors: set = set()
    monitors = []
    for r in rows:
        key = (r["monitor_name"], r["monitor_url"])
        if key not in seen_monitors:
            seen_monitors.add(key)
            monitors.append({"name": r["monitor_name"], "url": r["monitor_url"]})

    # Uptime percentage
    covered_seconds = covered_days * 86400
    uptime_pct = max(0.0, (1 - total_sec / covered_seconds) * 100) if covered_seconds > 0 else 100.0
    uptime_pct = min(100.0, uptime_pct)

    return {
        "total_incidents": len(rows),
        "date_range": {
            "start": min_dt.strftime("%d/%m/%Y"),
            "end": max_dt.strftime("%d/%m/%Y"),
            "days": covered_days,
        },
        "causes": dict(causes.most_common()),
        "duration_stats": {
            "avg_seconds": round(avg_sec, 1),
            "median_seconds": round(float(median_sec), 1),
            "p95_seconds": round(float(p95_sec), 1),
            "min_seconds": min_sec,
            "max_seconds": max_sec,
            "total_seconds": total_sec,
        },
        "peak_days": peak_days,
        "peak_hours": peak_hours,
        "monitors": monitors,
        "uptime_pct": round(uptime_pct, 3),
    }
