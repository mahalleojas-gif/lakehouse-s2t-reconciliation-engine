"""Decoupled HTML & JSON QA Gate Reporter for Project 01."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .engine import ReconSummary


def write_gate_json(summary: ReconSummary, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "platform": summary.platform,
        "source_table": summary.source_table,
        "target_table": summary.target_table,
        "watermark_cutoff": summary.watermark_cutoff,
        "gate_status": summary.gate_status,
        "results": [asdict(r) for r in summary.results],
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out_path


def write_html_scorecard(summary: ReconSummary, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows_html = "\n".join(
        f"<tr><td>{r.case_id}</td><td>{r.name}</td><td>{r.expected}</td><td>{r.actual}</td>"
        f"<td>{r.variance}</td><td class='{r.status.lower()}'>{r.status}</td><td>{r.detail}</td></tr>"
        for r in summary.results
    )
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>S2T QA Gate — {summary.target_table}</title>
<style>body{{font-family:system-ui,sans-serif;background:#070b14;color:#f1f5f9;padding:24px}}
table{{width:100%;border-collapse:collapse;margin-top:16px;font-size:13px}}
th,td{{padding:10px;border-bottom:1px solid #24304d;text-align:left}}
.pass{{color:#34d399;font-weight:700}}.warn{{color:#f5b53f;font-weight:700}}.fail{{color:#fb7185;font-weight:700}}</style>
</head><body>
<h1>Source-to-Silver QA Gate: {summary.gate_status}</h1>
<p>{summary.platform} · {summary.source_table} → {summary.target_table} · Cutoff: {summary.watermark_cutoff}</p>
<table><thead><tr><th>Case ID</th><th>Check</th><th>Expected</th><th>Actual</th><th>Variance</th><th>Status</th><th>Detail</th></tr></thead>
<tbody>{rows_html}</tbody></table></body></html>"""
    out_path.write_text(html, encoding="utf-8")
    return out_path
