-- ============================================================================
-- 04_views.sql
-- Power BI Reporting Views for Personal Expense Tracker and Budget Dashboard
-- Views: vw_monthly_spend_trend, vw_category_spend,
--        vw_budget_status, vw_refund_summary
-- ============================================================================

-- 1. Monthly Spend Trend View (for line/area charts and MoM KPIs)
CREATE OR REPLACE VIEW vw_monthly_spend_trend AS
WITH monthly_exp AS (
    SELECT
        d.year,
        d.month,
        d.month_key,
        d.month_name,
        COUNT(f.transaction_id) AS txn_count,
        ROUND(SUM(CASE WHEN f.is_refund = 0 THEN f.abs_amount ELSE 0 END), 2) AS gross_spend,
        ROUND(SUM(CASE WHEN f.is_refund = 1 THEN f.abs_amount ELSE 0 END), 2) AS refund_total,
        ROUND(SUM(f.signed_amount), 2) AS net_spend
    FROM FACT_EXPENSES f
    JOIN DIM_DATE d ON f.date_key = d.date_key
    GROUP BY d.year, d.month, d.month_key, d.month_name
),
monthly_bud AS (
    SELECT
        month_key,
        ROUND(SUM(allocated_budget), 2) AS total_budget
    FROM FACT_BUDGET
    GROUP BY month_key
)
SELECT
    e.year,
    e.month,
    e.month_key,
    e.month_name,
    e.txn_count,
    e.gross_spend,
    e.refund_total,
    e.net_spend,
    NVL(b.total_budget, 0) AS total_budget,
    ROUND(NVL(b.total_budget, 0) - e.net_spend, 2) AS budget_variance,
    ROUND((e.net_spend / NULLIF(b.total_budget, 0)) * 100, 2) AS budget_utilisation_pct,
    CASE
        WHEN e.net_spend > NVL(b.total_budget, 0) THEN 'BREACH'
        WHEN (e.net_spend / NULLIF(b.total_budget, 0)) * 100 >= 85 THEN 'WARNING'
        ELSE 'OK'
    END AS monthly_budget_status
FROM monthly_exp e
LEFT JOIN monthly_bud b ON e.month_key = b.month_key;

-- 2. Category Spend Summary View (for pie/donut and category ranking)
CREATE OR REPLACE VIEW vw_category_spend AS
SELECT
    c.category_id,
    c.category_name,
    c.category_group,
    COUNT(f.transaction_id) AS txn_count,
    ROUND(SUM(CASE WHEN f.is_refund = 0 THEN f.abs_amount ELSE 0 END), 2) AS gross_spend,
    ROUND(SUM(CASE WHEN f.is_refund = 1 THEN f.abs_amount ELSE 0 END), 2) AS refund_total,
    ROUND(SUM(f.signed_amount), 2) AS net_spend,
    ROUND(
        (SUM(f.signed_amount) /
         NULLIF(SUM(SUM(f.signed_amount)) OVER (), 0)) * 100,
        2
    ) AS net_spend_share_pct
FROM DIM_CATEGORY c
LEFT JOIN FACT_EXPENSES f ON c.category_id = f.category_id
GROUP BY c.category_id, c.category_name, c.category_group;

-- 3. Budget vs. Actual Status View (Month x Category granularity)
CREATE OR REPLACE VIEW vw_budget_status AS
SELECT
    b.month_key,
    b.year,
    b.month,
    c.category_id,
    c.category_name,
    c.category_group,
    b.allocated_budget,
    ROUND(NVL(SUM(CASE WHEN f.is_refund = 0 THEN f.abs_amount ELSE 0 END), 0), 2) AS gross_spend,
    ROUND(NVL(SUM(CASE WHEN f.is_refund = 1 THEN f.abs_amount ELSE 0 END), 0), 2) AS refund_total,
    ROUND(NVL(SUM(f.signed_amount), 0), 2) AS actual_net_spend,
    ROUND(b.allocated_budget - NVL(SUM(f.signed_amount), 0), 2) AS budget_variance,
    ROUND((NVL(SUM(f.signed_amount), 0) / NULLIF(b.allocated_budget, 0)) * 100, 2) AS utilisation_pct,
    CASE
        WHEN NVL(SUM(f.signed_amount), 0) > b.allocated_budget THEN 'BREACH'
        WHEN (NVL(SUM(f.signed_amount), 0) / NULLIF(b.allocated_budget, 0)) * 100 >= b.warning_threshold_pct THEN 'WARNING'
        ELSE 'OK'
    END AS budget_breach_flag
FROM FACT_BUDGET b
JOIN DIM_CATEGORY c ON b.category_id = c.category_id
LEFT JOIN (
    SELECT e.category_id, dt.month_key, e.is_refund, e.abs_amount, e.signed_amount
    FROM FACT_EXPENSES e
    JOIN DIM_DATE dt ON e.date_key = dt.date_key
) f ON b.category_id = f.category_id AND b.month_key = f.month_key
GROUP BY
    b.month_key, b.year, b.month, c.category_id,
    c.category_name, c.category_group, b.allocated_budget, b.warning_threshold_pct;

-- 4. Refund Summary View (for refund audit and net-vs-gross breakdown)
CREATE OR REPLACE VIEW vw_refund_summary AS
SELECT
    d.month_key,
    d.month_name,
    c.category_name,
    p.payment_mode_name,
    f.transaction_id,
    d.full_date AS refund_date,
    f.merchant,
    f.description,
    f.abs_amount AS refund_amount,
    f.signed_amount
FROM FACT_EXPENSES f
JOIN DIM_DATE d         ON f.date_key = d.date_key
JOIN DIM_CATEGORY c     ON f.category_id = c.category_id
JOIN DIM_PAYMENT_MODE p ON f.payment_mode_id = p.payment_mode_id
WHERE f.is_refund = 1;
