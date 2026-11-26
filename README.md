# Personal Expense Tracker and Budget Dashboard

**Project No:** 9 | **Domain:** Banking and Finance  
**Student Name:** Ishant Tripathi | **Roll No:** `<Your Roll Number>`  
**GitHub Repository:** https://github.com/IshantTripathi/HCL_Tech_Project.git  

---

## 1. Problem Statement

Personal expense exports across UPI, cards, net banking, and cash frequently suffer from missing categories, inconsistent formatting, refund entries that distort spending totals, and late-night month-end timestamps that risk misattribution. This project builds an end-to-end analytics pipeline using **Python**, **Oracle SQL & PL/SQL**, and **Power BI** to clean and categorise raw transactions, enforce a Star Schema warehouse, automate PL/SQL budget-breach alerts, reconcile totals across every tool, and surface interactive monthly spend insights.

---

## 2. Dataset & How to Use Your Own CSV

- `data/raw/expenses.csv` (`487` raw rows covering `Jan 2026 – Jun 2026`, `INR ₹`)
- `data/raw/monthly_budgets.csv` (`60` monthly category budget targets)

> **Replacing with personal/sample CSV data:**  
> Drop your own `expenses.csv` (columns: `transaction_id`, `transaction_date`, `transaction_time`, `merchant`, `description`, `category`, `payment_mode`, `amount`, `transaction_type`, `currency`, `notes`) and `monthly_budgets.csv` into `data/raw/`, then re-run `python/clean_data.py`.

---

## 3. Tech Stack

- **Data Cleaning & EDA:** Python 3 (`pandas`, `numpy`, `matplotlib`, `seaborn`, `jupyter`, `faker`, `sqlalchemy`)
- **Database & Alerting:** Oracle Database XE (`gvenzl/oracle-xe`), Oracle SQL, PL/SQL, `oracledb`
- **BI & Visualization:** Microsoft Power BI Desktop (Star Schema + DAX)
- **Version Control:** Git & GitHub

---

## 4. Folder Structure

```text
Personal-Expense-Tracker-and-Budget-Dashboard/
├── data/
│   ├── raw/                  # Source expenses.csv & monthly_budgets.csv
│   └── cleaned/              # Cleaned fact & dimension CSVs + quarantined_rows.csv
├── notebooks/
│   └── 01_cleaning_eda.ipynb # Interactive cleaning & EDA notebook
├── python/
│   ├── generate_data.py      # Realistic 6-month dataset generator with edge cases
│   ├── clean_data.py         # Cleaning, categorisation, test-case logging & charts
│   ├── load_to_oracle.py     # oracledb bulk loader & SQL INSERT exporter
│   └── render_diagram.py     # Star Schema PNG/SVG generator
├── sql/
│   ├── 01_ddl.sql            # Star schema DDL (PKs, FKs, constraints, indexes)
│   ├── 02_load.sql           # Load instructions & verification query
│   ├── 02_load_inserts.sql   # Executable SQL INSERT script
│   ├── 03_queries.sql        # Analytical & reconciliation queries (window functions)
│   ├── 04_views.sql          # Power BI reporting views
│   └── 05_budget_check.sql   # PL/SQL function & procedure for budget breach alerts
├── diagrams/
│   ├── star_schema.mmd       # Mermaid ER source
│   ├── star_schema.png       # Rendered Star Schema diagram (PNG)
│   └── star_schema.svg       # Rendered Star Schema diagram (SVG)
├── powerbi/
│   └── PowerBI_Build_Guide.md # Step-by-step DAX, relationships & dashboard guide
├── docs/
│   ├── Problem_Statement_and_KPIs.md
│   ├── Data_Quality_Report.md
│   ├── Verification.md
│   ├── Insights_Summary.md
│   └── Demo_Video_Script.md
├── reports/
│   ├── cleaning_metrics.json
│   └── charts/               # EDA PNG visualizations
├── demo_video/               # Place recorded demo video here
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 5. How to Run

### A. Python Setup & Cleaning Pipeline
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 1. (Optional) Regenerate sample raw CSVs
python python/generate_data.py

# 2. Clean, categorise, export Star Schema CSVs, and generate EDA charts
python python/clean_data.py
```

### B. Oracle Database XE (Docker) & PL/SQL Budget Check
If Oracle is not installed locally, start Oracle XE via Docker (`gvenzl/oracle-xe`):
```powershell
docker run -d --name oracle-xe -p 1521:1521 -e ORACLE_PASSWORD=OraclePassword123 gvenzl/oracle-xe
```
Then create the schema, load data, and run queries/PL-SQL:
```powershell
# 1. Execute sql/01_ddl.sql in SQL*Plus / SQLcl / SQL Developer
# 2. Load cleaned CSVs directly via Python oracledb:
python python/load_to_oracle.py --host localhost --port 1521 --service XEPDB1 --user SYSTEM --password OraclePassword123

# 3. Execute sql/03_queries.sql, sql/04_views.sql, and sql/05_budget_check.sql
```

### C. Power BI Dashboard
Follow [powerbi/PowerBI_Build_Guide.md](powerbi/PowerBI_Build_Guide.md) to import `data/cleaned/*.csv` (or Oracle views), configure relationships and DAX measures, and save as `powerbi/Expense_Tracker_Dashboard.pbix`.

---

## 6. KPIs & Key Findings

- **Gross Spend:** `₹504,846.57` | **Refund Total:** `₹13,398.80` (`2.65%`) | **Net Spend:** `₹491,447.77`
- **6-Month Budget:** `₹502,800.00` (`₹83,800/month`) -> **Overall Utilisation:** `97.74%` (`+₹11,352.23` variance)
- **Budget Breach Hotspots:** `17` Month × Category breaches (`16` warnings), led by **May 2026 Shopping & Apparel** (`219.00%` of budget) and **Apr 2026 Transport & Fuel** (`170.48%`).
- **Top Categories:** `Shopping & Apparel` (`₹119,560.52`), `Rent & Housing` (`₹100,800.00`), and `Groceries` (`₹85,051.55`) represent `62.1%` of net spend.
- **Payment Mix:** `UPI` leads volume (`50.2%` of expense count, `37.70%` of spend), while `Net Banking` has the highest average ticket (`₹3,711.70`).

---

## 7. Key Test-Case Handling Summary

| Test Case | Raw Count | How Handled | Outcome |
|---|---:|---|---|
| **Uncategorised Expenses** | 36 | Regex keyword rules on `merchant` + `description`; fallback to `Misc/Uncategorised` (`is_uncategorised = 1`) | `24` auto-categorised (`66.7%`); `12` retained (`₹6,661.12`, `1.32%`) |
| **Refund Entries** | 18 | Retained with `is_refund = 1`, positive `abs_amount`, negative `signed_amount` | `₹13,398.80` (`2.65%`); Gross & Net spend both auditable |
| **Month-End Boundaries** | 14 | Multi-format date parsing without UTC shift; flagged `month_end_flag = 1` | `14` late-night (`23:52–23:59`) entries accurately kept in month (`₹13,525.22`) |

---

## 8. Dashboard & EDA Previews

- **Star Schema:** [diagrams/star_schema.png](diagrams/star_schema.png)
- **Monthly Spend vs. Budget:** `reports/charts/01_monthly_gross_vs_net_spend.png`
- **Budget Utilisation Heatmap:** `reports/charts/03_budget_utilisation_heatmap.png`
- **Power BI Dashboard Screenshots:** *(Add screenshots of `powerbi/Expense_Tracker_Dashboard.pbix` after building in Power BI Desktop)*
