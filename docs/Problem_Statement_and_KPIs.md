# Problem Statement & KPI Definitions

**Project Title:** Personal Expense Tracker and Budget Dashboard  
**Project No:** 9 (Banking and Finance)  
**Tech Stack:** Python (`pandas`, `numpy`, `matplotlib`, `seaborn`), Oracle SQL & PL/SQL, Power BI Desktop

---

## 1. Problem Statement

Managing personal finances across multiple payment modes (UPI, debit cards, credit cards, net banking, and cash) often leads to fragmented transaction logs, uncategorised spending, untracked refunds, and silent budget overruns. Without a unified pipeline, raw bank/wallet CSV exports suffer from:

1. **Missing or inconsistent categories** (blank values, `"Uncategorised"`, inconsistent casing/whitespace), making category-level budgeting unreliable.
2. **Refund distortion** where cancelled orders or returns appear as negative amounts or separate `"Refund"` entries—if dropped or mis-signed, they skew gross vs. net spending.
3. **Month-end boundary ambiguity** where transactions recorded late on the last day of a month (e.g., `23:55` on Jan 31 or Mar 31) can shift into the following month under naive timezone/settlement parsing.
4. **Lack of automated budget alerting** and cross-tool reconciliation between raw CSV files, relational databases, and BI dashboards.

This project builds an end-to-end **Personal Expense Tracker and Budget Dashboard** that cleans and categorises raw transaction data in Python, loads it into an Oracle Star Schema with automated PL/SQL budget-breach detection, reconciles totals across every layer, and presents interactive monthly analytics in Power BI.

---

## 2. Objectives

1. **Standardize & Clean Raw Data (Python):** Parse multi-format dates, remove exact duplicates, normalize text casing/whitespace, apply keyword-based expense categorisation, and explicitly handle uncategorised transactions, refunds, and month-end boundary transactions.
2. **Model Data in a Star Schema (Oracle SQL):** Store cleaned transactions and monthly budgets in `FACT_EXPENSES`, `FACT_BUDGET`, `DIM_CATEGORY`, `DIM_DATE`, and `DIM_PAYMENT_MODE` with full referential integrity.
3. **Automate Budget Monitoring (PL/SQL):** Implement a PL/SQL procedure/function that evaluates actual spend against allocated monthly/category budgets and flags `BREACH`, `WARNING`, or `OK` statuses.
4. **Reconcile Across Tools:** Verify that monthly gross spend, refunds, and net spend match identically across the source CSV, Python (`pandas`), Oracle SQL views, and Power BI DAX measures.
5. **Deliver Actionable Insights (Power BI):** Provide an interactive dashboard with KPI cards, category breakdowns, monthly trends, budget-vs-actual comparisons, slicers, and drill-down hierarchies.

---

## 3. Scope

- **Time Period:** 6 months of personal banking/expense transactions (`January 2026` – `June 2026`).
- **Currency:** Indian Rupee (`₹` / INR).
- **Inclusions:** Personal expenses and refunds across 10 standard categories and 5 payment modes, paired with monthly category-level budget targets.
- **Exclusions:** Investment portfolios, loan EMI amortization schedules, tax filing, and live bank API scraping (uses reproducible CSV exports).

---

## 4. Key Performance Indicators (KPIs) & Definitions

All monetary KPIs are tracked in **INR (`₹`)** and reconciled across Python, Oracle SQL, and Power BI.

| # | KPI Name | Business Definition | Formula |
|---|----------|---------------------|---------|
| 1 | **Total Spend (Gross Spend)** | Total outflow from genuine purchase/expense transactions (excluding refunds). | $$\text{Total Spend} = \sum (\text{Expense Amount where } \text{is\_refund} = 0)$$ |
| 2 | **Refund Total** | Total value returned to the user from cancelled orders, returns, or cashback reversals. | $$\text{Refund Total} = \sum (\lvert \text{Amount} \rvert \text{ where } \text{is\_refund} = 1)$$ |
| 3 | **Net Spend** | Actual out-of-pocket expenditure after subtracting refunds from gross expenses. | $$\text{Net Spend} = \text{Total Spend} - \text{Refund Total}$$ |
| 4 | **Monthly Total Spend** | Gross or Net Spend aggregated for a given calendar month (`YYYY-MM`). | $$\text{Monthly Spend}_m = \sum_{t \in m} \text{Expense Amount}_t$$ |
| 5 | **Allocated Budget** | Planned maximum spending limit for a category in a specific month (or total monthly budget). | $$\text{Allocated Budget}_{m,c} = \text{Target Limit for Month } m, \text{ Category } c$$ |
| 6 | **Budget Variance (`₹`)** | Absolute difference between Allocated Budget and Actual Spend (positive = under budget; negative = overspent). | $$\text{Budget Variance (₹)} = \text{Allocated Budget} - \text{Actual Spend}$$ |
| 7 | **Budget Variance (`%`)** | Percentage deviation from the allocated budget. | $$\text{Budget Variance (\%)} = \left(\frac{\text{Allocated Budget} - \text{Actual Spend}}{\text{Allocated Budget}}\right) \times 100$$ |
| 8 | **Budget Utilisation (`%`)** | Percentage of the allocated budget consumed by actual spending. | $$\text{Budget Utilisation (\%)} = \left(\frac{\text{Actual Spend}}{\text{Allocated Budget}}\right) \times 100$$ |
| 9 | **Budget Breach Flag** | Categorical status alerting when actual spend nears or exceeds the allocated budget. | `BREACH` if $\text{Actual Spend} > \text{Allocated Budget}$ (Utilisation $> 100\%$); `WARNING` if $85\% \le \text{Utilisation} \le 100\%$; `OK` otherwise |
| 10 | **Spend by Category** | Distribution of gross/net spend across expense categories (`Food & Dining`, `Rent & Housing`, etc.). | $$\text{Category Share (\%)} = \left(\frac{\text{Category Spend}}{\text{Total Spend}}\right) \times 100$$ |
| 11 | **Spend by Payment Mode** | Breakdown of transactions and spend across `UPI`, `Credit Card`, `Debit Card`, `Net Banking`, and `Cash`. | $$\text{Mode Share (\%)} = \left(\frac{\text{Payment Mode Spend}}{\text{Total Spend}}\right) \times 100$$ |
| 12 | **Spend by Month (MoM Trend)** | Month-over-month spending trajectory and growth rate. | $$\text{MoM Change (\%)} = \left(\frac{\text{Spend}_m - \text{Spend}_{m-1}}{\text{Spend}_{m-1}}\right) \times 100$$ |
| 13 | **Refund Rate (`%`)** | Proportion of gross spending recovered via refunds. | $$\text{Refund Rate (\%)} = \left(\frac{\text{Refund Total}}{\text{Total Spend (Gross)}}\right) \times 100$$ |
| 14 | **Uncategorised Spend (`%`)** | Share of gross spend remaining in `Misc/Uncategorised` after automated keyword rules. | $$\text{Uncategorised Spend (\%)} = \left(\frac{\text{Uncategorised Spend}}{\text{Total Spend (Gross)}}\right) \times 100$$ |

---

## 5. Reconciliation Rule

Because refunds reduce net outflow while gross outflow reflects purchasing volume:
- **Oracle SQL & Power BI** evaluate **Budget Utilisation %** against **Net Spend** (or **Gross Spend**—explicitly documented as **Net Spend** in `vw_budget_status` and DAX so returned items do not falsely trigger a budget breach; both Gross and Net Spend are displayed side-by-side for full auditability).
- Every monthly report satisfies the accounting identity:
  $$\text{Net Spend} \equiv \text{Gross Spend} - \text{Refund Total}$$
