# Project 02 — Parallel Partner S3 JSON Schema & Credit-Rule Validator

Validates nested partner JSON payloads from AWS S3 **before** Bronze ingestion and Business Rules Engine (BRE) credit decisioning across 5 synthetic digital lending partners.

## Capabilities
- Concurrent validation via `ThreadPoolExecutor`
- Recursive nested JSON flattening across **7 synthetic analytics views**
- Mandatory-field enforcement, schema/type mismatch checks, and null nested attribute detection
- Flags extraction bugs where an outer column is `NULL` despite the value existing inside `raw_json`
- Credit-rule pre-BRE quarantine gate (`APPROVED` vs `QUARANTINED`)
