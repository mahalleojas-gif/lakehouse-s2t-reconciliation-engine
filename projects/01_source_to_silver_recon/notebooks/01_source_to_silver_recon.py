# Databricks notebook source
# MAGIC %md
# MAGIC # 01 — 15-Case Metadata-Driven Source-to-Silver Reconciliation
# MAGIC **Synthetic Demo Notebook** — No proprietary tables, credentials, or job IDs.

# COMMAND ----------
import json
from pathlib import Path
from src.engine import run_15_case_recon
from src.reporter import write_gate_json, write_html_scorecard

cfg = json.loads(Path("../configs/s2t_rules.json").read_text())["tables"][0]
print("Loaded metadata rule for:", cfg["target_table"])
