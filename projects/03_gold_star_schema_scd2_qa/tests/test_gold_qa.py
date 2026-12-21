"""Tests for Project 03 — Gold Star Schema & SCD Type 2 QA."""
import importlib.util
import sys
from decimal import Decimal
from pathlib import Path

_DIR = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("p03_gold_qa", _DIR / "src" / "gold_qa.py")
_MOD = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _MOD
_SPEC.loader.exec_module(_MOD)


def test_detects_grain_dups_and_orphan_fks():
    facts = [
        {"loan_key": "L1", "snapshot_date": "2026-12-01", "customer_sk": "C1"},
        {"loan_key": "L1", "snapshot_date": "2026-12-01", "customer_sk": "C1"},
        {"loan_key": "L2", "snapshot_date": "2026-12-01", "customer_sk": "C_ORPHAN"},
    ]
    dims = [{"customer_sk": "C1"}]
    assert _MOD.check_fact_grain_duplicates(facts, ["loan_key", "snapshot_date"]) == [("L1", "2026-12-01")]
    assert _MOD.check_orphan_foreign_keys(facts, dims, "customer_sk", "customer_sk") == ["C_ORPHAN"]


def test_detects_scd2_overlap_and_multi_active():
    dims = [
        {"business_key": "BK1", "eff_start_date": "2025-01-01", "eff_end_date": "2026-06-30", "is_current": 1},
        {"business_key": "BK1", "eff_start_date": "2026-06-01", "eff_end_date": "9999-12-31", "is_current": 1},
    ]
    res = _MOD.check_scd2_invariants(dims, "business_key")
    assert res["multi_active"] == ["BK1"]
    assert len(res["overlaps"]) == 1


def test_exact_decimal_totals_and_md5_parity():
    silver = [{"pk": "1", "disbursement_amt": "0.10", "fee_amt": "0.20"}]
    gold = [{"pk": "1", "disbursement_amt": "0.10", "fee_amt": "0.20"}]
    diffs = _MOD.compare_exact_decimal_totals(silver, gold, ["disbursement_amt", "fee_amt"])
    assert diffs["disbursement_amt"] == Decimal("0.00")
    assert _MOD.composite_md5_diff_count(silver, gold, "pk", ["disbursement_amt", "fee_amt"]) == 0
