"""Tests for Project 02 — Parallel Partner S3 JSON Validator."""
import importlib.util
import json
from pathlib import Path

_DIR = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("p02_validator", _DIR / "src" / "validator.py")
_MOD = importlib.util.module_from_spec(_SPEC)
import sys
sys.modules[_SPEC.name] = _MOD
_SPEC.loader.exec_module(_MOD)

SCHEMA = json.loads((_DIR / "configs" / "partner_schemas.json").read_text(encoding="utf-8"))


def test_parallel_batch_approves_valid_and_quarantines_bad_payloads():
    payloads = [
        {
            "application_id": "APP-001", "partner_code": "PARTNER_A", "outer_loan_id": "LN-101",
            "applicant": {"full_name": "A. Demo", "annual_income": 650000, "credit_score": 745},
        },
        {
            "application_id": "APP-002", "partner_code": "PARTNER_B", "outer_loan_id": None,
            "applicant": {"full_name": "B. Demo", "annual_income": None, "credit_score": 610},
            "raw_json": {"applicant_details": {"external_loan_id": "EXT-992"}},
        },
    ]
    results = _MOD.validate_batch_parallel(payloads, SCHEMA, max_workers=2)
    assert results[0].status == "APPROVED"
    assert results[1].status == "QUARANTINED"
    assert "MISSING_OR_NULL:applicant.annual_income" in results[1].issues
    assert "EXTRACTION_DEFECT:outer_loan_id_null_but_present_in_raw_json" in results[1].issues
    assert "CREDIT_RULE:score_below_650" in results[1].issues
    assert len(SCHEMA["analytics_views"]) == 7
