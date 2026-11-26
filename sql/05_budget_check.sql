-- ============================================================================
-- 05_budget_check.sql
-- PL/SQL Function & Stored Procedure for Automated Budget Breach Detection
-- ============================================================================

SET SERVEROUTPUT ON;

-- 1. Function: fn_get_budget_status
-- Returns 'BREACH', 'WARNING', or 'OK' for a given month_key and category_name
CREATE OR REPLACE FUNCTION fn_get_budget_status (
    p_month_key     IN VARCHAR2,
    p_category_name IN VARCHAR2
) RETURN VARCHAR2 IS
    v_budget     NUMBER(12, 2);
    v_threshold  NUMBER(5, 2);
    v_actual     NUMBER(12, 2);
    v_util_pct   NUMBER(7, 2);
BEGIN
    SELECT b.allocated_budget, b.warning_threshold_pct
    INTO   v_budget, v_threshold
    FROM   FACT_BUDGET b
    JOIN   DIM_CATEGORY c ON b.category_id = c.category_id
    WHERE  b.month_key = p_month_key
      AND  UPPER(c.category_name) = UPPER(p_category_name);

    SELECT NVL(SUM(f.signed_amount), 0)
    INTO   v_actual
    FROM   FACT_EXPENSES f
    JOIN   DIM_DATE d     ON f.date_key = d.date_key
    JOIN   DIM_CATEGORY c ON f.category_id = c.category_id
    WHERE  d.month_key = p_month_key
      AND  UPPER(c.category_name) = UPPER(p_category_name);

    IF v_budget = 0 THEN
        RETURN CASE WHEN v_actual > 0 THEN 'BREACH' ELSE 'OK' END;
    END IF;

    v_util_pct := (v_actual / v_budget) * 100;

    IF v_actual > v_budget THEN
        RETURN 'BREACH';
    ELSIF v_util_pct >= v_threshold THEN
        RETURN 'WARNING';
    ELSE
        RETURN 'OK';
    END IF;
EXCEPTION
    WHEN NO_DATA_FOUND THEN
        RETURN 'NO_BUDGET';
END fn_get_budget_status;
/

-- 2. Procedure: sp_check_monthly_budgets
-- Evaluates all category budgets for a month (or ALL months if NULL),
-- prints alerts via DBMS_OUTPUT, and logs BREACH / WARNING entries into BUDGET_ALERT_LOG.
CREATE OR REPLACE PROCEDURE sp_check_monthly_budgets (
    p_month_key IN VARCHAR2 DEFAULT NULL
) IS
    CURSOR cur_budgets IS
        SELECT
            b.month_key,
            c.category_name,
            b.allocated_budget,
            b.warning_threshold_pct,
            ROUND(NVL(SUM(f.signed_amount), 0), 2) AS actual_net_spend
        FROM FACT_BUDGET b
        JOIN DIM_CATEGORY c ON b.category_id = c.category_id
        LEFT JOIN (
            SELECT e.category_id, dt.month_key, e.signed_amount
            FROM FACT_EXPENSES e
            JOIN DIM_DATE dt ON e.date_key = dt.date_key
        ) f ON b.category_id = f.category_id AND b.month_key = f.month_key
        WHERE (p_month_key IS NULL OR b.month_key = p_month_key)
        GROUP BY b.month_key, c.category_name, b.allocated_budget, b.warning_threshold_pct
        ORDER BY b.month_key, c.category_name;

    v_util_pct   NUMBER(7, 2);
    v_status     VARCHAR2(20);
    v_msg        VARCHAR2(400);
    v_breaches   NUMBER := 0;
    v_warnings   NUMBER := 0;
BEGIN
    DELETE FROM BUDGET_ALERT_LOG
    WHERE p_month_key IS NULL OR month_key = p_month_key;

    DBMS_OUTPUT.PUT_LINE('====================================================================');
    DBMS_OUTPUT.PUT_LINE('PL/SQL BUDGET CHECK REPORT | Filter: ' || NVL(p_month_key, 'ALL MONTHS'));
    DBMS_OUTPUT.PUT_LINE('====================================================================');

    FOR rec IN cur_budgets LOOP
        IF rec.allocated_budget > 0 THEN
            v_util_pct := ROUND((rec.actual_net_spend / rec.allocated_budget) * 100, 2);
        ELSE
            v_util_pct := 0;
        END IF;

        IF rec.actual_net_spend > rec.allocated_budget THEN
            v_status := 'BREACH';
            v_breaches := v_breaches + 1;
            v_msg := 'ALERT [BREACH]: ' || rec.month_key || ' | ' || rec.category_name ||
                     ' spent INR ' || TO_CHAR(rec.actual_net_spend, '999,990.00') ||
                     ' vs budget INR ' || TO_CHAR(rec.allocated_budget, '999,990.00') ||
                     ' (' || TO_CHAR(v_util_pct, '990.99') || '%)';
            DBMS_OUTPUT.PUT_LINE(v_msg);
        ELSIF v_util_pct >= rec.warning_threshold_pct THEN
            v_status := 'WARNING';
            v_warnings := v_warnings + 1;
            v_msg := 'NOTICE [WARNING]: ' || rec.month_key || ' | ' || rec.category_name ||
                     ' at ' || TO_CHAR(v_util_pct, '990.99') || '% of budget';
            DBMS_OUTPUT.PUT_LINE(v_msg);
        ELSE
            v_status := 'OK';
            v_msg := 'Within budget (' || TO_CHAR(v_util_pct, '990.99') || '%)';
        END IF;

        INSERT INTO BUDGET_ALERT_LOG (
            month_key, category_name, allocated_budget,
            actual_net_spend, utilisation_pct, alert_status, alert_message
        ) VALUES (
            rec.month_key, rec.category_name, rec.allocated_budget,
            rec.actual_net_spend, v_util_pct, v_status, v_msg
        );
    END LOOP;

    COMMIT;
    DBMS_OUTPUT.PUT_LINE('--------------------------------------------------------------------');
    DBMS_OUTPUT.PUT_LINE('Summary -> Breaches: ' || v_breaches || ' | Warnings: ' || v_warnings);
    DBMS_OUTPUT.PUT_LINE('====================================================================');
END sp_check_monthly_budgets;
/

-- 3. Execute the PL/SQL budget check across all loaded months
BEGIN
    sp_check_monthly_budgets(NULL);
END;
/

-- Inspect logged breaches & warnings
SELECT month_key, category_name, allocated_budget, actual_net_spend, utilisation_pct, alert_status
FROM BUDGET_ALERT_LOG
WHERE alert_status IN ('BREACH', 'WARNING')
ORDER BY month_key, utilisation_pct DESC;
