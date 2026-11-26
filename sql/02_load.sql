-- ============================================================================
-- 02_load.sql
-- Loading Cleaned CSVs into Oracle Star Schema Tables
--
-- OPTION A (Recommended): Run Python loader using `oracledb` thin mode:
--     python python/load_to_oracle.py --host localhost --port 1521 --service XEPDB1 --user expense_user --password <your_password>
--
-- OPTION B: Use SQL*Loader (sqlldr) with the control logic documented below,
-- or run the generated INSERT script (sql/02_load_inserts.sql) created by:
--     python python/load_to_oracle.py --export-sql-only
-- ============================================================================

-- Example SQL*Loader command for FACT_EXPENSES (run from project root):
-- sqlldr userid=expense_user/<password>@localhost:1521/XEPDB1 control=sql/load_expenses.ctl log=sql/load_expenses.log

-- Quick Row Count Verification Query after loading:
SELECT 'DIM_CATEGORY'     AS table_name, COUNT(*) AS row_count FROM DIM_CATEGORY
UNION ALL
SELECT 'DIM_PAYMENT_MODE' AS table_name, COUNT(*) AS row_count FROM DIM_PAYMENT_MODE
UNION ALL
SELECT 'DIM_DATE'         AS table_name, COUNT(*) AS row_count FROM DIM_DATE
UNION ALL
SELECT 'FACT_BUDGET'      AS table_name, COUNT(*) AS row_count FROM FACT_BUDGET
UNION ALL
SELECT 'FACT_EXPENSES'    AS table_name, COUNT(*) AS row_count FROM FACT_EXPENSES;
