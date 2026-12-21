# Project 01 — 15-Case Metadata-Driven Source-to-Silver Reconciliation Suite

Validates RDBMS source tables (`CoreLendingA / B / C / D`) against Silver ODS Delta tables using 15 parameterized, metadata-driven test cases.

## 15 Standardized Test Cases
- `TC_S2T_001` Schema & column presence check
- `TC_S2T_002` Data-type compatibility check (schema drift)
- `TC_S2T_003` Full active row-count parity
- `TC_S2T_004` Incremental watermark cutoff reconciliation (separating post-watermark OLTP rows from true missing)
- `TC_S2T_005` Null incremental timestamp check (`updated_at IS NULL` risk)
- `TC_S2T_006` Primary-key uniqueness (zero duplicates)
- `TC_S2T_007` Mandatory-column null check
- `TC_S2T_008` True missing rows (`OnlyInSource` pre-watermark)
- `TC_S2T_009` Ghost / orphan rows (`OnlyInSilver` active after source purge)
- `TC_S2T_010` Composite MD5 row-level hash parity
- `TC_S2T_011` Exact `DECIMAL(18,2)` monetary sum parity (zero float drift)
- `TC_S2T_012` CDC soft-delete / active-flag segregation
- `TC_S2T_013` Future-dated watermark guardrail (rejects poisoned future timestamps)
- `TC_S2T_014` Trimmed string / fixed-width `CHAR` whitespace check
- `TC_S2T_015` Idempotent rerun verification (zero duplicate inflation on replay)
