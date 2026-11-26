# Power BI Build Guide (`Expense_Tracker_Dashboard.pbix`)

> **Final File Location:** Save your completed Power BI file to:  
> `powerbi/Expense_Tracker_Dashboard.pbix`

Power BI Desktop is a Windows-native GUI application, so the `.pbix` binary must be built inside Power BI Desktop using the cleaned datasets (or Oracle views) prepared by this project. Follow these exact click-by-click steps.

---

## 1. Import Data into Power BI Desktop

You can import either the **cleaned CSVs** (simplest & fastest) or connect directly to **Oracle XE views**:

### Option A: Import Cleaned CSVs (Recommended for Offline & Viva Portability)
1. Open **Power BI Desktop** -> Click **Home -> Get Data -> Text/CSV**.
2. Import each of the following 5 files from `data/cleaned/`:
   - `expenses_cleaned.csv` -> rename query to `FACT_EXPENSES`
   - `budgets_cleaned.csv` -> rename query to `FACT_BUDGET`
   - `dim_category.csv` -> rename query to `DIM_CATEGORY`
   - `dim_date.csv` -> rename query to `DIM_DATE`
   - `dim_payment_mode.csv` -> rename query to `DIM_PAYMENT_MODE`
3. In **Power Query Editor** (`Transform Data`):
   - Verify `DIM_DATE[full_date]` and `FACT_EXPENSES[transaction_date_iso]` are type **Date**.
   - Verify `abs_amount`, `signed_amount`, and `allocated_budget` are **Decimal Number** (or **Fixed Decimal Number** formatted as `₹ Currency`).
   - Verify `date_key`, `category_id`, `payment_mode_id`, `year`, `month`, `is_refund`, `is_uncategorised`, `month_end_flag` are **Whole Number**.
4. Click **Close & Apply**.

### Option B: Connect Directly to Oracle Database Views
1. Click **Home -> Get Data -> Database -> Oracle database**.
2. Server: `localhost:1521/XEPDB1` (Import mode).
3. Select `DIM_CATEGORY`, `DIM_DATE`, `DIM_PAYMENT_MODE`, `FACT_BUDGET`, `FACT_EXPENSES` (or the reporting views `VW_MONTHLY_SPEND_TREND`, `VW_CATEGORY_SPEND`, `VW_BUDGET_STATUS`, `VW_REFUND_SUMMARY`).

---

## 2. Configure Star Schema Relationships (Model View)

Open **Model View** (left sidebar) and verify/create these **Single-direction (1-to-Many)** relationships:

| From (Dimension - One) | To (Fact - Many) | Cardinality | Cross-filter Direction |
|---|---|---|---|
| `DIM_DATE[date_key]` | `FACT_EXPENSES[date_key]` | `1 : *` | Single |
| `DIM_CATEGORY[category_id]` | `FACT_EXPENSES[category_id]` | `1 : *` | Single |
| `DIM_PAYMENT_MODE[payment_mode_id]` | `FACT_EXPENSES[payment_mode_id]` | `1 : *` | Single |
| `DIM_CATEGORY[category_id]` | `FACT_BUDGET[category_id]` | `1 : *` | Single |

> **Tip:** Right-click `DIM_DATE` -> **Mark as date table** -> select `full_date`.  
> In **Data View**, select `DIM_DATE[month_name]` -> **Sort by column** -> `DIM_DATE[month]` (so Jan 2026 appears before Feb 2026, not alphabetically).  
> Also create a shared `MonthKey` relationship or keep `month_key` on `DIM_DATE` and `FACT_BUDGET`: if slicing by `DIM_DATE[month_name]`, add a calculated bridge or a `DIM_MONTH` lookup, OR connect `FACT_BUDGET` to a month table / use `TREATAS` in DAX (already handled in `Total Budget` below so `DIM_DATE[month_key]` filters both facts cleanly!).

---

## 3. Create DAX Measures

Right-click `FACT_EXPENSES` -> **New Measure** and add these 7 core measures (format currency measures as `₹ Indian Rupee`, percentages as `0.00%`):

```dax
Total Spend =
CALCULATE(
    SUM(FACT_EXPENSES[abs_amount]),
    FACT_EXPENSES[is_refund] = 0
)
```

```dax
Refund Total =
CALCULATE(
    SUM(FACT_EXPENSES[abs_amount]),
    FACT_EXPENSES[is_refund] = 1
)
```

```dax
Net Spend =
SUM(FACT_EXPENSES[signed_amount])
```

```dax
Total Budget =
CALCULATE(
    SUM(FACT_BUDGET[allocated_budget]),
    TREATAS(VALUES(DIM_DATE[month_key]), FACT_BUDGET[month_key])
)
```

```dax
Budget Variance =
[Total Budget] - [Net Spend]
```

```dax
Budget Utilisation % =
DIVIDE([Net Spend], [Total Budget], 0)
```

```dax
Budget Breach Status =
VAR Util = [Budget Utilisation %]
RETURN
SWITCH(
    TRUE(),
    [Total Budget] = 0, "No Budget",
    Util > 1, "BREACH",
    Util >= 0.85, "WARNING",
    "OK"
)
```

Optional Bonus KPI Measures (recommended for Data Quality Card / Tooltip):

```dax
Refund Rate % =
DIVIDE([Refund Total], [Total Spend], 0)
```

```dax
Uncategorised Spend % =
DIVIDE(
    CALCULATE(SUM(FACT_EXPENSES[signed_amount]), FACT_EXPENSES[is_uncategorised] = 1),
    [Total Spend],
    0
)
```

---

## 4. Dashboard Pages, Visuals & Required Interactivity

### Page 1: Executive Spend & Budget Overview
1. **Top Row — 5 KPI Cards:**
   - `Total Spend` (Gross)
   - `Refund Total`
   - `Net Spend`
   - `Total Budget`
   - `Budget Utilisation %` (apply conditional formatting: Red if `> 100%`, Amber if `>= 85%`, Green otherwise)
2. **Left Slicer Pane (Required Slicers):**
   - **Month Slicer:** `DIM_DATE[month_name]` (Dropdown or Tile list)
   - **Category Slicer:** `DIM_CATEGORY[category_name]` (Multi-select Dropdown)
   - **Transaction Type Slicer:** `FACT_EXPENSES[transaction_type]` (`Expense` / `Refund`)
3. **Center-Left Visual — Category Donut / Pie Chart:**
   - **Legend:** `DIM_CATEGORY[category_name]`
   - **Values:** `[Net Spend]`
   - **Drill-down Hierarchy:** Drag `DIM_CATEGORY[category_name]` and `FACT_EXPENSES[merchant]` into Legend/Details to enable **Category -> Merchant drill-down**.
4. **Center-Right Visual — Monthly Spend Trend Line Chart:**
   - **X-axis Hierarchy (Required Drill-down):** Drag `DIM_DATE[year]`, `DIM_DATE[month_name]`, and `DIM_DATE[day]` into the X-axis to enable **Year -> Month -> Day drill-down**.
   - **Y-axis:** `[Total Spend]`, `[Net Spend]`, and `[Total Budget]` (dashed line).
5. **Bottom-Left Visual — Budget vs. Actual Clustered Bar Chart:**
   - **Y-axis:** `DIM_CATEGORY[category_name]`
   - **X-axis:** `[Total Budget]` and `[Net Spend]`
   - Enable data labels and tooltip showing `[Budget Variance]` and `[Budget Breach Status]`.

### Page 2: Transaction Audit & Test Case Explorer
1. **Transaction Breakdown Table (Matrix / Table Visual):**
   - Columns: `transaction_id`, `transaction_date_iso`, `transaction_time`, `category`, `merchant`, `payment_mode`, `transaction_type`, `signed_amount`, `spend_bucket`, `month_end_flag`, `is_uncategorised`.
   - Conditional formatting on `transaction_type` (`Refund` in teal/green) and `signed_amount`.
2. **Payment Mode Donut Chart:** `DIM_PAYMENT_MODE[payment_mode_name]` vs `[Total Spend]`.
3. **Test Case Slicers / Cards:** Quick filters for `is_refund = 1`, `is_uncategorised = 1`, and `month_end_flag = 1`.

---

## 5. Save & Export
1. Save the workbook as `powerbi/Expense_Tracker_Dashboard.pbix`.
2. Take 2–3 clean screenshots of the dashboard (`Page 1` and `Page 2`) and place them in `reports/charts/` (or `docs/`) to embed in `README.md` and show in your viva presentation.
