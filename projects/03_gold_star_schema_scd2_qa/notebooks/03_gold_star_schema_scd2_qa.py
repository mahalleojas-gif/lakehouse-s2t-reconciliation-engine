# Databricks notebook source
# MAGIC %md
# MAGIC # 03 — Gold Star Schema, Grain, Orphan FK & SCD Type 2 QA Suite
# MAGIC Validates Star Schema marts against Silver ODS using exact `DECIMAL(18,2)` arithmetic and composite MD5 hashing.

# COMMAND ----------
print("See ../sql/gold_audit_queries.sql and ../src/gold_qa.py for reusable checks.")
