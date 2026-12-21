"""Parallel AWS S3 Partner JSON Schema & Pre-BRE Credit-Rule Validator."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any


@dataclass
class PayloadValidationResult:
    partner_code: str
    application_id: str
    status: str  # APPROVED | QUARANTINED
    issues: list[str] = field(default_factory=list)
    flattened_keys: int = 0


def flatten_json(obj: Any, prefix: str = "") -> dict[str, Any]:
    """Recursively flatten nested JSON dicts/lists into dotted paths."""
    out: dict[str, Any] = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else k
            if isinstance(v, (dict, list)):
                out.update(flatten_json(v, key))
            else:
                out[key] = v
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            key = f"{prefix}[{idx}]"
            if isinstance(item, (dict, list)):
                out.update(flatten_json(item, key))
            else:
                out[key] = item
    return out


def validate_payload(payload: dict[str, Any], schema: dict[str, Any]) -> PayloadValidationResult:
    flat = flatten_json(payload)
    issues: list[str] = []

    # 1. Mandatory fields & null nested attributes
    for req in schema["mandatory_fields"]:
        val = flat.get(req)
        if val is None or (isinstance(val, str) and not val.strip()):
            issues.append(f"MISSING_OR_NULL:{req}")

    # 2. Schema / type validation
    for path, expected in schema["field_types"].items():
        val = flat.get(path)
        if val is None:
            continue
        if expected == "str" and not isinstance(val, str):
            issues.append(f"TYPE_MISMATCH:{path}({type(val).__name__})")
        elif expected == "int" and (not isinstance(val, int) or isinstance(val, bool)):
            issues.append(f"TYPE_MISMATCH:{path}({type(val).__name__})")
        elif expected == "number" and (not isinstance(val, (int, float)) or isinstance(val, bool)):
            issues.append(f"TYPE_MISMATCH:{path}({type(val).__name__})")

    # 3. Extraction bug detector: outer column NULL while raw_json carries nested ID
    if payload.get("outer_loan_id") is None and flat.get("raw_json.applicant_details.external_loan_id"):
        issues.append("EXTRACTION_DEFECT:outer_loan_id_null_but_present_in_raw_json")

    # 4. Pre-BRE credit-rule checks
    score = flat.get("applicant.credit_score")
    if isinstance(score, int) and score < schema["min_credit_score"]:
        issues.append(f"CREDIT_RULE:score_below_{schema['min_credit_score']}")

    income = flat.get("applicant.annual_income")
    if isinstance(income, (int, float)) and income < schema["min_annual_income"]:
        issues.append(f"CREDIT_RULE:income_below_{schema['min_annual_income']}")

    return PayloadValidationResult(
        partner_code=str(flat.get("partner_code", "UNKNOWN")),
        application_id=str(flat.get("application_id", "UNKNOWN")),
        status="APPROVED" if not issues else "QUARANTINED",
        issues=issues,
        flattened_keys=len(flat),
    )


def validate_batch_parallel(
    payloads: list[dict[str, Any]],
    schema: dict[str, Any],
    max_workers: int = 4,
) -> list[PayloadValidationResult]:
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        return list(pool.map(lambda p: validate_payload(p, schema), payloads))
