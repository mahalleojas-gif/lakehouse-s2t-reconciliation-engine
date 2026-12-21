# Databricks notebook source
# MAGIC %md
# MAGIC # 02 — Parallel Partner S3 JSON Schema & Pre-BRE Credit-Rule Validator
# MAGIC Validates 5 synthetic lending partners across 7 flattened analytics views prior to Bronze ingestion.

# COMMAND ----------
import json
from pathlib import Path
from src.validator import validate_batch_parallel

schema = json.loads(Path("../configs/partner_schemas.json").read_text())
print("Analytics views configured:", len(schema["analytics_views"]))
