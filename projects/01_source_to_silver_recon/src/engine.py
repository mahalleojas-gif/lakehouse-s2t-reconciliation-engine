"""15-Case Metadata-Driven Source-to-Silver Reconciliation Engine (Synthetic Demo)."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any


@dataclass
class CheckResult:
    case_id: str
    name: str
    status: str  # PASS | FAIL | WARN
    expected: str
    actual: str
    variance: str
    detail: str = ""


@dataclass
class ReconSummary:
    platform: str
    source_table: str
    target_table: str
    watermark_cutoff: str
    results: list[CheckResult] = field(default_factory=list)

    @property
    def gate_status(self) -> str:
        statuses = {r.status for r in self.results}
        if "FAIL" in statuses:
            return "FAIL"
        if "WARN" in statuses:
            return "WARN"
        return "PASS"


def _row_md5(row: dict[str, Any], cols: list[str]) -> str:
    payload = "|".join(str(row.get(c, "")).strip() for c in sorted(cols))
    return hashlib.md5(payload.encode("utf-8")).hexdigest()


def _parse_ts(val: Any) -> datetime | None:
    if not val:
        return None
    return datetime.fromisoformat(str(val).replace("Z", ""))


def run_15_case_recon(
    source_rows: list[dict[str, Any]],
    silver_rows: list[dict[str, Any]],
    silver_rerun_rows: list[dict[str, Any]],
    config: dict[str, Any],
    reference_now: str = "2026-12-02T00:00:00",
) -> ReconSummary:
    """Execute all 15 standardized Source-to-Silver validation checks."""
    pks: list[str] = config["primary_keys"]
    wm_col: str = config["watermark_col"]
    active_col: str = config["active_flag_col"]
    mandatory_cols: list[str] = config["mandatory_cols"]
    monetary_cols: list[str] = config["monetary_cols"]
    trim_cols: list[str] = config.get("string_trim_cols", [])
    expected_schema: dict[str, str] = config["expected_schema"]
    cutoff = _parse_ts(config["watermark_cutoff"])
    now_dt = _parse_ts(reference_now)
    tol = Decimal(str(config.get("tolerance", "0.00")))

    def pk_tuple(row: dict[str, Any]) -> tuple[Any, ...]:
        return tuple(row.get(k) for k in pks)

    summary = ReconSummary(
        platform=config["platform"],
        source_table=config["source_table"],
        target_table=config["target_table"],
        watermark_cutoff=config["watermark_cutoff"],
    )

    # TC_S2T_001: Schema & column presence
    src_cols = set(source_rows[0].keys()) if source_rows else set()
    tgt_cols = set(silver_rows[0].keys()) if silver_rows else set()
    missing_cols = sorted(set(expected_schema) - tgt_cols)
    summary.results.append(CheckResult(
        "TC_S2T_001", "Schema Column Presence",
        "PASS" if not missing_cols and src_cols == tgt_cols else "FAIL",
        str(sorted(expected_schema)), str(sorted(tgt_cols)), str(len(missing_cols)),
        f"Missing columns: {missing_cols}" if missing_cols else "Exact column parity",
    ))

    # TC_S2T_002: Basic schema / type drift check
    drift = []
    for row in silver_rows:
        for col, dtype in expected_schema.items():
            val = row.get(col)
            if val is None:
                continue
            if dtype == "int" and not isinstance(val, int):
                drift.append(f"{col}:{type(val).__name__}")
            elif dtype == "decimal":
                try:
                    Decimal(str(val))
                except Exception:
                    drift.append(f"{col}:non-decimal")
    drift = sorted(set(drift))
    summary.results.append(CheckResult(
        "TC_S2T_002", "Schema Drift / Type Check",
        "PASS" if not drift else "FAIL", "0 drifts", str(len(drift)), str(len(drift)),
        ", ".join(drift) if drift else "No type drift detected",
    ))

    src_active = [r for r in source_rows if r.get(active_col) == 1]
    tgt_active = [r for r in silver_rows if r.get(active_col) == 1]

    # TC_S2T_003: Full active count parity
    cnt_diff = len(tgt_active) - len(src_active)
    summary.results.append(CheckResult(
        "TC_S2T_003", "Full Active Row Count",
        "PASS" if cnt_diff == 0 else "WARN",
        str(len(src_active)), str(len(tgt_active)), str(cnt_diff),
        "Active counts align" if cnt_diff == 0 else "Inspect watermark segregation (TC_S2T_004)",
    ))

    # TC_S2T_004: Post-watermark OLTP timing vs true missing
    src_pre_wm = [r for r in src_active if (_parse_ts(r.get(wm_col)) or datetime.min) <= cutoff]
    src_post_wm = [r for r in src_active if (_parse_ts(r.get(wm_col)) or datetime.min) > cutoff]
    tgt_map = {pk_tuple(r): r for r in tgt_active}
    pre_missing = [pk_tuple(r) for r in src_pre_wm if pk_tuple(r) not in tgt_map]
    summary.results.append(CheckResult(
        "TC_S2T_004", "Watermark Cutoff Segregation",
        "PASS" if not pre_missing else "FAIL",
        "0 pre-WM missing", str(len(pre_missing)), str(len(src_post_wm)),
        f"Post-WM expected-new OLTP rows: {len(src_post_wm)}",
    ))

    # TC_S2T_005: Null incremental timestamp risk
    null_wm = [pk_tuple(r) for r in src_active if not r.get(wm_col)]
    summary.results.append(CheckResult(
        "TC_S2T_005", "Null Incremental Timestamp Check",
        "PASS" if not null_wm else "FAIL", "0", str(len(null_wm)), str(len(null_wm)),
        "No NULL watermarks" if not null_wm else f"Rows invisible to CDC: {null_wm}",
    ))

    # TC_S2T_006: PK uniqueness
    tgt_pks = [pk_tuple(r) for r in tgt_active]
    dup_cnt = len(tgt_pks) - len(set(tgt_pks))
    summary.results.append(CheckResult(
        "TC_S2T_006", "Primary-Key Uniqueness",
        "PASS" if dup_cnt == 0 else "FAIL", "0 duplicates", str(dup_cnt), str(dup_cnt),
    ))

    # TC_S2T_007: Mandatory column nulls
    null_hits = sum(
        1 for r in tgt_active for c in mandatory_cols if r.get(c) is None or str(r.get(c)).strip() == ""
    )
    summary.results.append(CheckResult(
        "TC_S2T_007", "Mandatory Column Null Check",
        "PASS" if null_hits == 0 else "FAIL", "0", str(null_hits), str(null_hits),
    ))

    # TC_S2T_008: True missing (pre-watermark OnlyInSource)
    summary.results.append(CheckResult(
        "TC_S2T_008", "True Missing (Pre-WM OnlyInSource)",
        "PASS" if not pre_missing else "FAIL", "0", str(len(pre_missing)), str(len(pre_missing)),
    ))

    # TC_S2T_009: Ghost / orphan rows (OnlyInSilver active)
    src_active_pks = {pk_tuple(r) for r in src_active}
    ghosts = [pk_tuple(r) for r in tgt_active if pk_tuple(r) not in src_active_pks]
    summary.results.append(CheckResult(
        "TC_S2T_009", "Ghost / Orphan Active Rows",
        "PASS" if not ghosts else "FAIL", "0", str(len(ghosts)), str(len(ghosts)),
    ))

    # TC_S2T_010: Composite MD5 row-level hash parity (matched pre-WM active rows)
    hash_cols = sorted(expected_schema.keys())
    hash_mismatches = 0
    for r in src_pre_wm:
        pk = pk_tuple(r)
        if pk in tgt_map and _row_md5(r, hash_cols) != _row_md5(tgt_map[pk], hash_cols):
            hash_mismatches += 1
    summary.results.append(CheckResult(
        "TC_S2T_010", "Composite MD5 Row Hash Parity",
        "PASS" if hash_mismatches == 0 else "FAIL", "0 mismatches", str(hash_mismatches), str(hash_mismatches),
    ))

    # TC_S2T_011: Exact Decimal monetary sum parity (pre-WM active rows)
    max_dec_diff = Decimal("0.00")
    for col in monetary_cols:
        s_sum = sum((Decimal(str(r.get(col, "0"))) for r in src_pre_wm), Decimal("0.00"))
        t_sum = sum((Decimal(str(r.get(col, "0"))) for r in tgt_active if pk_tuple(r) in {pk_tuple(x) for x in src_pre_wm}), Decimal("0.00"))
        max_dec_diff = max(max_dec_diff, abs(t_sum - s_sum))
    summary.results.append(CheckResult(
        "TC_S2T_011", "Exact Decimal Monetary Parity",
        "PASS" if max_dec_diff <= tol else "FAIL",
        f"<= {tol}", str(max_dec_diff), str(max_dec_diff),
        "Exact DECIMAL arithmetic (zero IEEE-754 float drift)",
    ))

    # TC_S2T_012: CDC soft-delete / active-flag segregation
    src_inactive = {pk_tuple(r) for r in source_rows if r.get(active_col) == 0}
    still_active = sorted(src_inactive & set(tgt_pks))
    summary.results.append(CheckResult(
        "TC_S2T_012", "CDC Soft-Delete Segregation",
        "PASS" if not still_active else "FAIL", "0 leaked", str(len(still_active)), str(len(still_active)),
    ))

    # TC_S2T_013: Future-dated watermark guardrail
    future_rows = [
        pk_tuple(r) for r in source_rows
        if r.get(wm_col) and (_parse_ts(r.get(wm_col)) > now_dt)
    ]
    summary.results.append(CheckResult(
        "TC_S2T_013", "Future Watermark Guardrail",
        "PASS" if not future_rows else "FAIL", "0 future dates", str(len(future_rows)), str(len(future_rows)),
        "Guards against poisoned future timestamps freezing incremental loads",
    ))

    # TC_S2T_014: Fixed-width CHAR trailing whitespace check
    untrimmed = [
        f"{pk_tuple(r)}:{c}" for r in tgt_active for c in trim_cols
        if isinstance(r.get(c), str) and r.get(c) != r.get(c).strip()
    ]
    summary.results.append(CheckResult(
        "TC_S2T_014", "Trimmed String / CHAR Hygiene",
        "PASS" if not untrimmed else "WARN", "0 untrimmed", str(len(untrimmed)), str(len(untrimmed)),
    ))

    # TC_S2T_015: Idempotent rerun verification
    rerun_pks = [pk_tuple(r) for r in silver_rerun_rows if r.get(active_col) == 1]
    idemp_diff = len(rerun_pks) - len(set(rerun_pks))
    summary.results.append(CheckResult(
        "TC_S2T_015", "Idempotent Rerun Safety",
        "PASS" if idemp_diff == 0 and len(rerun_pks) == len(tgt_active) else "FAIL",
        str(len(tgt_active)), str(len(rerun_pks)), str(len(rerun_pks) - len(tgt_active)),
    ))

    return summary
