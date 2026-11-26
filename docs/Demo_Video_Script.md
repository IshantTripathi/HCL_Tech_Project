# Demo Video Recording Script (4–5 Minutes)

**Target File Location:** `demo_video/Expense_Tracker_Demo.mp4`  
**Target Duration:** ~4 minutes 30 seconds  
**Presenter:** Ishant Tripathi  

---

## [00:00 – 00:40] Introduction & Problem Statement (40 sec)
- **Screen:** GitHub Repository / `README.md` and `docs/Problem_Statement_and_KPIs.md`.
- **Narration:**
  > "Hello everyone, I am Ishant Tripathi, a 2nd-year B.Tech Data Analytics student. For Project 9 in Banking and Finance, I built an end-to-end **Personal Expense Tracker and Budget Dashboard** using **Python, Oracle SQL & PL/SQL, and Power BI**.  
  > Personal bank exports are messy—missing categories, inconsistent payment labels, refunds mixed with expenses, and late-night month-end transactions. My pipeline solves this by cleaning 6 months of transactions in Python, modeling them in an Oracle Star Schema with automated PL/SQL budget breach detection, reconciling totals across all layers, and visualizing insights in Power BI."

---

## [00:40 – 01:40] Dataset & Python Cleaning Pipeline (60 sec)
- **Screen:** Open `data/raw/expenses.csv`, then run `python/clean_data.py` in terminal (or walk through `notebooks/01_cleaning_eda.ipynb` + `docs/Data_Quality_Report.md`).
- **Narration:**
  > "We start with `487` raw rows across January to June 2026. Running `clean_data.py` removes `6` exact duplicate rows and quarantines `3` corrupted rows—one null amount, one invalid date, and one zero-amount ping—leaving **`478` clean rows**.  
  > Let's highlight our three key test cases:  
  > First, **Uncategorised expenses**: out of `36` missing or uncategorised rows, rule-based keyword matching recovers `24` (`66.7%`), and `12` ambiguous entries stay as `Misc/Uncategorised` (`1.32%` of gross spend) so totals reconcile.  
  > Second, **Refund entries**: `18` refunds totaling **₹13,398.80** are kept with an `is_refund` flag and negative `signed_amount`, giving us Gross Spend of **₹504,846.57** and Net Spend of **₹491,447.77**.  
  > Third, **Month-end boundaries**: `14` late-night transactions between `23:52` and `23:59` on the last day of each month are parsed cleanly across mixed date formats without shifting into the next month."

---

## [01:40 – 02:45] Star Schema, Oracle SQL & PL/SQL Budget Check (65 sec)
- **Screen:** Open `diagrams/star_schema.png`, then show `sql/01_ddl.sql`, `sql/04_views.sql`, and `sql/05_budget_check.sql`.
- **Narration:**
  > "Next is database design. I modeled a Star Schema with two fact tables—`FACT_EXPENSES` and `FACT_BUDGET`—and three dimensions: `DIM_DATE`, `DIM_CATEGORY`, and `DIM_PAYMENT_MODE`.  
  > `01_ddl.sql` enforces primary keys, foreign keys, and check constraints. `python/load_to_oracle.py` loads the cleaned CSVs into Oracle XE via `oracledb`.  
  > In `03_queries.sql` and `04_views.sql`, we compute monthly trends, category rankings using `DENSE_RANK`, running totals with `SUM() OVER`, and four Power BI views.  
  > Finally, `05_budget_check.sql` implements `fn_get_budget_status` and procedure `sp_check_monthly_budgets`, which evaluates every month and category against its budget and flags **`17` BREACHes** and **`16` WARNINGs** into `BUDGET_ALERT_LOG`."

---

## [02:45 – 03:50] Power BI Dashboard & Cross-Tool Reconciliation (65 sec)
- **Screen:** Open `powerbi/Expense_Tracker_Dashboard.pbix` (interact with Month/Category/Type slicers, drill down Year -> Month -> Day and Category -> Merchant) + briefly show `docs/Verification.md`.
- **Narration:**
  > "In Power BI, our Star Schema connects the 5 tables with 7 DAX measures including `Total Spend`, `Refund Total`, `Net Spend`, `Total Budget`, `Budget Variance`, `Budget Utilisation %`, and `Budget Breach Status`.  
  > Here on Page 1 we see the KPI cards, the category donut chart with Category-to-Merchant drill-down, the monthly spend trend line with Year-Month-Day drill-down, and the Budget vs. Actual comparison showing May 2026 peaking at `119.7%` overall utilisation—driven by Shopping & Apparel at `219%`.  
  > Filtering by `Refund` or toggling months confirms exact reconciliation across Source CSV, Python, Oracle SQL, and Power BI—for example, March 2026 Net Spend matches at **₹81,311.14** across all tools."

---

## [03:50 – 04:30] Key Insights & Closing (40 sec)
- **Screen:** Show `reports/charts/03_budget_utilisation_heatmap.png` and `docs/Insights_Summary.md`.
- **Narration:**
  > "To summarize key findings: Shopping, Rent, and Groceries drive `62.1%` of net spend, Food & Dining is the highest-frequency category with `135` orders, and UPI leads transaction volume (`50.2%` of expenses) while Net Banking carries the largest average ticket (`₹3,711.70`).  
  > All code, SQL scripts, documentation, and verification tables are pushed to GitHub. Thank you!"
