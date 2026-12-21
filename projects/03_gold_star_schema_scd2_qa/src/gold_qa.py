"""Gold Star Schema, Grain, Orphan FK, SCD Type 2 & Exact Decimal QA Suite."""
from __future__ import annotations

import hashlib
from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Any


def check_fact_grain_duplicates(rows: list[dict[str, Any]], grain_cols: list[str]) -> list[tuple[Any, ...]]:
    seen: set[tuple[Any, ...]] = set()
    dups: list[tuple[Any, ...]] = []
    for r in rows:
        key = tuple(r.get(c) for c in grain_cols)
        if key in seen:
            dups.append(key)
        seen.add(key)
    return dups


def check_orphan_foreign_keys(
    fact_rows: list[dict[str, Any]],
    dim_rows: list[dict[str, Any]],
    fk_col: str,
    dim_pk: str,
) -> list[Any]:
    valid_keys = {r.get(dim_pk) for r in dim_rows}
    return sorted({r.get(fk_col) for r in fact_rows if r.get(fk_col) not in valid_keys})


def check_scd2_invariants(dim_rows: list[dict[str, Any]], business_key: str) -> dict[str, list[Any]]:
    """Checks 1:1 active grain, valid eff_start <= eff_end, and zero overlapping intervals."""
    by_bk: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    for r in dim_rows:
        by_bk[r.get(business_key)].append(r)

    multi_active: list[Any] = []
    invalid_bounds: list[Any] = []
    overlaps: list[Any] = []

    for bk, recs in by_bk.items():
        if sum(1 for x in recs if x.get("is_current") == 1) > 1:
            multi_active.append(bk)
        ordered = sorted(recs, key=lambda x: x["eff_start_date"])
        for i, rec in enumerate(ordered):
            s = date.fromisoformat(rec["eff_start_date"])
            e = date.fromisoformat(rec["eff_end_date"])
            if s > e:
                invalid_bounds.append((bk, rec["eff_start_date"], rec["eff_end_date"]))
            if i + 1 < len(ordered):
                next_s = date.fromisoformat(ordered[i + 1]["eff_start_date"])
                if e >= next_s:
                    overlaps.append((bk, rec["eff_end_date"], ordered[i + 1]["eff_start_date"]))

    return {"multi_active": multi_active, "invalid_bounds": invalid_bounds, "overlaps": overlaps}


def compare_exact_decimal_totals(
    silver_rows: list[dict[str, Any]],
    gold_rows: list[dict[str, Any]],
    cols: list[str],
) -> dict[str, Decimal]:
    """Compare monetary sums using exact Decimal arithmetic (no IEEE-754 float drift)."""
    diffs: dict[str, Decimal] = {}
    for c in cols:
        s_total = sum((Decimal(str(r.get(c, "0"))) for r in silver_rows), Decimal("0.00"))
        g_total = sum((Decimal(str(r.get(c, "0"))) for r in gold_rows), Decimal("0.00"))
        diffs[c] = g_total - s_total
    return diffs


def composite_md5_diff_count(
    silver_rows: list[dict[str, Any]],
    gold_rows: list[dict[str, Any]],
    pk_col: str,
    cols: list[str],
) -> int:
    def _h(row: dict[str, Any]) -> str:
        return hashlib.md5("|".join(str(row.get(c, "")) for c in cols).encode()).hexdigest()

    s_map = {r[pk_col]: _h(r) for r in silver_rows}
    g_map = {r[pk_col]: _h(r) for r in gold_rows}
    keys = set(s_map) | set(g_map)
    return sum(1 for k in keys if s_map.get(k) != g_map.get(k))
