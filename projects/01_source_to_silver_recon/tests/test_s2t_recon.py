"""Tests for Project 01 — 15-Case Metadata-Driven Source-to-Silver Recon."""
import json
from pathlib import Path

from src.engine import run_15_case_recon
from src.reporter import write_gate_json, write_html_scorecard

CFG = json.loads(
    (Path(__file__).resolve().parents[1] / "configs" / "s2t_rules.json").read_text(encoding="utf-8")
)["tables"][0]


def _sample_clean():
    src = [
        {"account_id": "A1001", "customer_id": "C01", "branch_code": "BR01", "status_code": "ACTIVE",
         "disbursed_amt": "100000.10", "outstanding_amt": "80000.05", "is_active": 1, "updated_at": "2026-12-01T10:00:00"},
        {"account_id": "A1002", "customer_id": "C02", "branch_code": "BR02", "status_code": "ACTIVE",
         "disbursed_amt": "250000.25", "outstanding_amt": "210000.00", "is_active": 1, "updated_at": "2026-12-01T17:59:59"},
        {"account_id": "A1003", "customer_id": "C03", "branch_code": "BR03", "status_code": "CLOSED",
         "disbursed_amt": "50000.00", "outstanding_amt": "0.00", "is_active": 0, "updated_at": "2026-11-30T12:00:00"},
        # Legitimate post-watermark OLTP row (expected new, NOT true missing)
        {"account_id": "A1004", "customer_id": "C04", "branch_code": "BR01", "status_code": "ACTIVE",
         "disbursed_amt": "75000.00", "outstanding_amt": "75000.00", "is_active": 1, "updated_at": "2026-12-01T19:15:00"},
    ]
    silver = [
        {"account_id": "A1001", "customer_id": "C01", "branch_code": "BR01", "status_code": "ACTIVE",
         "disbursed_amt": "100000.10", "outstanding_amt": "80000.05", "is_active": 1, "updated_at": "2026-12-01T10:00:00"},
        {"account_id": "A1002", "customer_id": "C02", "branch_code": "BR02", "status_code": "ACTIVE",
         "disbursed_amt": "250000.25", "outstanding_amt": "210000.00", "is_active": 1, "updated_at": "2026-12-01T17:59:59"},
        {"account_id": "A1003", "customer_id": "C03", "branch_code": "BR03", "status_code": "CLOSED",
         "disbursed_amt": "50000.00", "outstanding_amt": "0.00", "is_active": 0, "updated_at": "2026-11-30T12:00:00"},
    ]
    return src, silver


def test_post_watermark_is_not_flagged_as_true_missing():
    src, silver = _sample_clean()
    summary = run_15_case_recon(src, silver, silver, CFG)
    by_id = {r.case_id: r for r in summary.results}
    assert len(summary.results) == 15
    assert by_id["TC_S2T_004"].status == "PASS"
    assert by_id["TC_S2T_008"].status == "PASS"
    assert by_id["TC_S2T_010"].status == "PASS"
    assert by_id["TC_S2T_011"].status == "PASS"
    assert by_id["TC_S2T_015"].status == "PASS"


def test_detects_poisoned_future_watermark_and_null_wm():
    src, silver = _sample_clean()
    src.append({
        "account_id": "A9999", "customer_id": "C99", "branch_code": "BR01", "status_code": "ACTIVE",
        "disbursed_amt": "100.00", "outstanding_amt": "100.00", "is_active": 1, "updated_at": "2044-07-24T00:00:00",
    })
    src[0]["updated_at"] = None
    summary = run_15_case_recon(src, silver, silver, CFG)
    by_id = {r.case_id: r for r in summary.results}
    assert by_id["TC_S2T_013"].status == "FAIL"
    assert by_id["TC_S2T_005"].status == "FAIL"
    assert summary.gate_status == "FAIL"


def test_detects_untrimmed_char_and_duplicate_on_rerun(tmp_path):
    src, silver = _sample_clean()
    silver[0]["branch_code"] = "BR01    "
    rerun_with_dup = silver + [silver[0]]
    summary = run_15_case_recon(src, silver, rerun_with_dup, CFG)
    by_id = {r.case_id: r for r in summary.results}
    assert by_id["TC_S2T_014"].status == "WARN"
    assert by_id["TC_S2T_015"].status == "FAIL"
    assert write_gate_json(summary, tmp_path / "gate.json").exists()
    assert write_html_scorecard(summary, tmp_path / "report.html").exists()
