# Lakehouse S2T & Medallion Quality Engine

[![CI - Lakehouse QA Suites](https://github.com/mahalleojas-gif/lakehouse-s2t-reconciliation-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/mahalleojas-gif/lakehouse-s2t-reconciliation-engine/actions/workflows/ci.yml)
![Synthetic Data](https://img.shields.io/badge/data-100%25%20synthetic-0d9488)
![Python](https://img.shields.io/badge/python-3.11%2B-3b6cf0)

**Pillar 1 — Lakehouse Quality Engineering** | Three modular, metadata-driven QA suites covering the full Databricks Medallion pipeline (`AWS S3 Partner JSON → Bronze → Silver ODS → Gold Star Schema Marts`).

> **Confidentiality Notice:** All schemas, table names, partner payloads, metrics, and records in this repository are **100% synthetic mock data** created strictly to demonstrate engineering architecture and validation logic. No proprietary employer data, schemas, job IDs, or credentials are included.

## Architecture Overview

```mermaid
flowchart LR
    A["AWS S3 Partner JSON<br/>(5 Mock Partners)"] --> B["Project 02:<br/>Parallel JSON &amp; Credit-Rule<br/>Validator (Pre-BRE Gate)"]
    B --> C["Bronze Layer"]
    D["RDBMS Sources<br/>(CoreLendingA / B / C / D)"] --> E["Project 01:<br/>15-Case Source-to-Silver<br/>Reconciliation Engine"]
    C --> E
    E --> F["Silver ODS Layer"]
    F --> G["Project 03:<br/>Gold Star Schema, Grain<br/>&amp; SCD Type 2 QA Suite"]
    G --> H["Gold Marts &amp;<br/>Workflow Promotion Gate"]
```

## Sub-Projects (3 Individual Validation Suites / Notebooks)

| # | Sub-Project | Layer | Core Validation Capabilities |
|---|-------------|-------|------------------------------|
| **01** | [`projects/01_source_to_silver_recon`](projects/01_source_to_silver_recon/) | RDBMS → Silver ODS | 15 standardized metadata-driven test cases: full/incremental counts, CDC parity, watermark boundary segregation (pre/post/null), schema drift, duplicate PKs, idempotent rerun safety, composite MD5 hashing & exact `Decimal` sums, plus HTML/JSON QA gate scorecard |
| **02** | [`projects/02_partner_s3_json_validator`](projects/02_partner_s3_json_validator/) | S3 JSON → Bronze / BRE | Parallel `ThreadPoolExecutor` validator: nested JSON flattening across 7 analytics views, mandatory-field enforcement, schema/type mismatch checks, null nested attribute detection & credit-rule pre-BRE quarantine gate |
| **03** | [`projects/03_gold_star_schema_scd2_qa`](projects/03_gold_star_schema_scd2_qa/) | Silver → Gold Marts | Star Schema QA: fact-grain uniqueness, orphan foreign keys, 1:1 active grain, SCD Type 2 overlapping date interval detection (`LEAD()`), exact `DECIMAL(18,2)` arithmetic (zero IEEE-754 drift), composite MD5 parity & UAT-vs-Prod checks |

## Sample Generated 15-Case QA Gate Report (Project 01)

![Sample Source-to-Silver 15-Case QA Gate Report](docs/sample_qa_gate_report.png)

## Quickstart (Run All 3 Suites Locally)

```bash
pip install -r requirements.txt
pytest -v
```

Each sub-project also ships a Databricks-ready percent-format notebook under `notebooks/` and synthetic JSON/CSV fixtures under `data/synthetic/`.

## Repository Structure

```text
lakehouse-s2t-reconciliation-engine/
├── .github/workflows/ci.yml
├── pyproject.toml
├── requirements.txt
└── projects/
    ├── 01_source_to_silver_recon/
    │   ├── configs/s2t_rules.json
    │   ├── data/synthetic/
    │   ├── notebooks/01_source_to_silver_recon.py
    │   ├── src/{engine.py,reporter.py}
    │   └── tests/test_s2t_recon.py
    ├── 02_partner_s3_json_validator/
    │   ├── configs/partner_schemas.json
    │   ├── data/synthetic/
    │   ├── notebooks/02_partner_s3_json_validator.py
    │   ├── src/validator.py
    │   └── tests/test_json_validator.py
    └── 03_gold_star_schema_scd2_qa/
        ├── configs/gold_mart_rules.json
        ├── data/synthetic/
        ├── notebooks/03_gold_star_schema_scd2_qa.py
        ├── sql/gold_audit_queries.sql
        ├── src/gold_qa.py
        └── tests/test_gold_qa.py
```

## Engineering Design Principles
- **Zero Hard-Coded Dates, Keys or Thresholds:** All table metadata, primary keys, decimal scales, and tolerances live in `configs/*.json`.
- **Logic Separated from Reporting:** Validation engines return structured result contracts; reporters render HTML/JSON/Excel artifacts independently.
- **Exact Financial Arithmetic:** Uses Python `Decimal` / SQL `DECIMAL(18,2)` everywhere — never binary `FLOAT` / `DOUBLE`.
- **CI-Verified:** GitHub Actions runs all `pytest` suites automatically on every push and PR.

---
*Built by **Ojas Mahalle** — Data QA & ETL Automation Engineer*
