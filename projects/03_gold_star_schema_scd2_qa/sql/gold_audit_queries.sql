-- Synthetic Gold Star Schema & SCD Type 2 Audit Queries (Spark SQL / Databricks SQL)

-- 1. Fact-Grain Uniqueness Check
SELECT loan_key, snapshot_date, COUNT(*) AS dup_cnt
FROM gold_loan_mart.fact_loan_snapshot
GROUP BY loan_key, snapshot_date
HAVING COUNT(*) > 1;

-- 2. Orphan Foreign Key Check
SELECT f.customer_sk, COUNT(*) AS orphan_rows
FROM gold_loan_mart.fact_loan_snapshot f
LEFT JOIN gold_loan_mart.dim_customer d
  ON f.customer_sk = d.customer_sk
WHERE d.customer_sk IS NULL
GROUP BY f.customer_sk;

-- 3. SCD Type 2 Overlapping Date Intervals (LEAD Window)
WITH ordered AS (
  SELECT
    business_key,
    eff_start_date,
    eff_end_date,
    LEAD(eff_start_date) OVER (PARTITION BY business_key ORDER BY eff_start_date) AS next_start
  FROM gold_loan_mart.dim_customer
)
SELECT *
FROM ordered
WHERE next_start IS NOT NULL
  AND eff_end_date >= next_start;

-- 4. 1:1 Active Grain Enforcement
SELECT business_key, COUNT(*) AS active_cnt
FROM gold_loan_mart.dim_customer
WHERE is_current = 1
GROUP BY business_key
HAVING COUNT(*) > 1;

-- 5. Exact Decimal Monetary Reconciliation (Avoids IEEE-754 Float Drift)
SELECT
  CAST(SUM(CAST(disbursement_amt AS DECIMAL(18,2))) AS DECIMAL(18,2)) AS total_disbursed
FROM gold_loan_mart.fact_loan_snapshot;
