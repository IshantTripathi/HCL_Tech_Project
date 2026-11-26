-- ============================================================================
-- 03_queries.sql
-- Analytical & Reconciliation Queries for Personal Expense Tracker (Oracle SQL)
-- Covers: Monthly reconciliation, Category spend, Refunds, Uncategorised items,
-- Month-end boundaries, Budget breaches, and Window Functions (RANK, SUM OVER).
-- ============================================================================

-- 1. Monthly Spend & Reconciliation Summary (Gross, Refunds, Net, Running Total)
SELECT
    d.month_key,
    d.month_name,
    COUNT(f.transaction_id) AS total_transactions,
    ROUND(SUM(CASE WHEN f.is_refund = 0 THEN f.abs_amount ELSE 0 END), 2) AS gross_spend_inr,
    ROUND(SUM(CASE WHEN f.is_refund = 1 THEN f.abs_amount ELSE 0 END), 2) AS refund_total_inr,
    ROUND(SUM(f.signed_amount), 2) AS net_spend_inr,
    ROUND(
        SUM(SUM(f.signed_amount)) OVER (ORDER BY d.month_key),
        2
    ) AS cumulative_net_spend_inr
FROM FACT_EXPENSES f
JOIN DIM_DATE d ON f.date_key = d.date_key
GROUP BY d.month_key, d.month_name
ORDER BY d.month_key;

-- 2. Spend by Category and Month with Category Rank per Month (DENSE_RANK)
SELECT
    d.month_key,
    c.category_name,
    COUNT(f.transaction_id) AS txn_count,
    ROUND(SUM(CASE WHEN f.is_refund = 0 THEN f.abs_amount ELSE 0 END), 2) AS gross_spend_inr,
    ROUND(SUM(f.signed_amount), 2) AS net_spend_inr,
    DENSE_RANK() OVER (
        PARTITION BY d.month_key
        ORDER BY SUM(f.signed_amount) DESC
    ) AS monthly_spend_rank
FROM FACT_EXPENSES f
JOIN DIM_DATE d     ON f.date_key = d.date_key
JOIN DIM_CATEGORY c ON f.category_id = c.category_id
GROUP BY d.month_key, c.category_name
ORDER BY d.month_key, monthly_spend_rank;

-- 3. Refund Entries & Net vs. Gross Spend Impact by Month
SELECT
    d.month_key,
    COUNT(CASE WHEN f.is_refund = 1 THEN 1 END) AS refund_count,
    ROUND(SUM(CASE WHEN f.is_refund = 0 THEN f.abs_amount ELSE 0 END), 2) AS gross_spend_inr,
    ROUND(SUM(CASE WHEN f.is_refund = 1 THEN f.abs_amount ELSE 0 END), 2) AS refund_total_inr,
    ROUND(SUM(f.signed_amount), 2) AS net_spend_inr,
    ROUND(
        (SUM(CASE WHEN f.is_refund = 1 THEN f.abs_amount ELSE 0 END) /
         NULLIF(SUM(CASE WHEN f.is_refund = 0 THEN f.abs_amount ELSE 0 END), 0)) * 100,
        2
    ) AS refund_rate_pct
FROM FACT_EXPENSES f
JOIN DIM_DATE d ON f.date_key = d.date_key
GROUP BY d.month_key
ORDER BY d.month_key;

-- 4. Uncategorised Expenses Audit (Count, Amount, and % of Gross Spend)
SELECT
    f.category_source,
    COUNT(f.transaction_id) AS txn_count,
    ROUND(SUM(f.signed_amount), 2) AS net_amount_inr,
    ROUND(
        (SUM(f.signed_amount) /
         NULLIF((SELECT SUM(abs_amount) FROM FACT_EXPENSES WHERE is_refund = 0), 0)) * 100,
        2
    ) AS pct_of_gross_spend
FROM FACT_EXPENSES f
GROUP BY f.category_source
ORDER BY txn_count DESC;

-- Detailed list of remaining uncategorised transactions
SELECT
    f.transaction_id,
    d.full_date,
    f.transaction_time,
    f.merchant,
    f.description,
    p.payment_mode_name,
    f.signed_amount
FROM FACT_EXPENSES f
JOIN DIM_DATE d         ON f.date_key = d.date_key
JOIN DIM_PAYMENT_MODE p ON f.payment_mode_id = p.payment_mode_id
WHERE f.is_uncategorised = 1
ORDER BY d.full_date, f.transaction_time;

-- 5. Month-End Boundary Transactions Verification (Last Day & Late Night >= 23:00)
SELECT
    f.transaction_id,
    d.full_date,
    f.transaction_time,
    d.month_key AS assigned_month_key,
    c.category_name,
    f.merchant,
    f.signed_amount,
    f.month_end_flag,
    f.late_month_end_flag
FROM FACT_EXPENSES f
JOIN DIM_DATE d     ON f.date_key = d.date_key
JOIN DIM_CATEGORY c ON f.category_id = c.category_id
WHERE f.month_end_flag = 1
ORDER BY d.full_date, f.transaction_time;

-- 6. Budget vs. Actual Spend & Breach Identification (Month x Category)
SELECT
    b.month_key,
    c.category_name,
    b.allocated_budget AS allocated_budget_inr,
    ROUND(NVL(SUM(f.signed_amount), 0), 2) AS actual_net_spend_inr,
    ROUND(b.allocated_budget - NVL(SUM(f.signed_amount), 0), 2) AS variance_inr,
    ROUND((NVL(SUM(f.signed_amount), 0) / NULLIF(b.allocated_budget, 0)) * 100, 2) AS utilisation_pct,
    CASE
        WHEN NVL(SUM(f.signed_amount), 0) > b.allocated_budget THEN 'BREACH'
        WHEN (NVL(SUM(f.signed_amount), 0) / NULLIF(b.allocated_budget, 0)) * 100 >= b.warning_threshold_pct THEN 'WARNING'
        ELSE 'OK'
    END AS budget_status
FROM FACT_BUDGET b
JOIN DIM_CATEGORY c ON b.category_id = c.category_id
LEFT JOIN (
    SELECT e.category_id, dt.month_key, e.signed_amount
    FROM FACT_EXPENSES e
    JOIN DIM_DATE dt ON e.date_key = dt.date_key
) f ON b.category_id = f.category_id AND b.month_key = f.month_key
GROUP BY b.month_key, c.category_name, b.allocated_budget, b.warning_threshold_pct
ORDER BY b.month_key, utilisation_pct DESC;

-- 7. Payment Mode Mix with Share of Gross Spend
SELECT
    p.payment_mode_name,
    p.channel_type,
    COUNT(f.transaction_id) AS expense_txn_count,
    ROUND(SUM(f.abs_amount), 2) AS gross_spend_inr,
    ROUND(AVG(f.abs_amount), 2) AS avg_ticket_inr,
    ROUND(
        (SUM(f.abs_amount) / SUM(SUM(f.abs_amount)) OVER ()) * 100,
        2
    ) AS spend_share_pct
FROM FACT_EXPENSES f
JOIN DIM_PAYMENT_MODE p ON f.payment_mode_id = p.payment_mode_id
WHERE f.is_refund = 0
GROUP BY p.payment_mode_name, p.channel_type
ORDER BY gross_spend_inr DESC;
