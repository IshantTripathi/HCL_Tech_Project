# Data Quality Report

**Project:** Personal Expense Tracker and Budget Dashboard  
**Input Files:** `data/raw/expenses.csv`, `data/raw/monthly_budgets.csv`  
**Cleaning Script:** [clean_data.py](../python/clean_data.py)  
**Cleaned Output:** `data/cleaned/expenses_cleaned.csv`, `data/cleaned/budgets_cleaned.csv`, `data/cleaned/quarantined_rows.csv`

---

## 1. Row Count Reconciliation (Before vs. After)

| Metric | Count | Notes |
|---|---:|---|
| **Raw Expense Rows (`expenses.csv`)** | **487** | 6-month export (`Jan 2026` – `Jun 2026`) |
| Exact Duplicates Removed | -6 | Identical `transaction_id` records from export re-runs |
| Invalid / Corrupted Rows Quarantined | -3 | Saved in `data/cleaned/quarantined_rows.csv` for audit |
| **Cleaned Expense Rows (`expenses_cleaned.csv`)** | **478** | Exact match: `487 - 6 - 3 = 478` |
| **Raw & Cleaned Budget Rows (`budgets_cleaned.csv`)** | **60** | 6 months × 10 categories (0 dropped) |

### Quarantined Invalid Rows (`data/cleaned/quarantined_rows.csv`)
1. `TXN-9901` (`2026-02-14`, `Unknown App`) — `amount = NaN` (failed payment gateway sync).
2. `TXN-9902` (`INVALID_DATE`, `DMart`, `₹540.00`) — unparseable date string.
3. `TXN-9903` (`2026-04-19`, `Test Merchant`, `₹0.00`) — zero-value card verification ping.

---

## 2. Null & Blank Value Audit (Before vs. After)

| Column | Raw Null / Blank Count | Cleaned Null Count | Remediation Applied |
|---|---:|---:|---|
| `transaction_id` | 0 | 0 | Whitespace trimmed |
| `transaction_date` | 0 (1 unparseable) | 0 | Multi-format parser (`YYYY-MM-DD`, `DD-MM-YYYY`, `YYYY/MM/DD`); 1 invalid quarantined |
| `transaction_time` | 0 | 0 | Validated `HH:MM:SS` |
| `merchant` | 0 | 0 | Whitespace collapsed, converted to Title Case |
| `description` | 0 | 0 | Whitespace normalized |
| `category` | **19** (plus 17 `"Uncategorised"` / `"N/A"`) | **0** | Rule-based keyword mapping + `"Misc/Uncategorised"` fallback |
| `payment_mode` | 0 | 0 | Standardized casing (`upi`, `UPI`, `debit card` -> `UPI`, `Debit Card`) |
| `amount` | **1** (plus 1 zero-amount) | **0** | Corrupted rows quarantined; split into `abs_amount` & `signed_amount` |
| `transaction_type` | 0 | 0 | Normalized to `Expense` / `Refund` |
| `currency` | 0 | 0 | Normalized to `INR` |
| `notes` | 374 | 0 (empty string) | Preserved cleanly as optional text |

---

## 3. Handling of Key Test Cases (With Exact Logged Counts)

### Test Case A: Uncategorised Expenses
- **Initial Uncategorised / Missing Rows:** `36` rows (`19` blank/null + `17` tagged `"Uncategorised"`, `"uncategorized"`, or `"N/A"`).
- **Rule-Based Auto-Categorisation:** `24` rows matched deterministic regex keyword patterns on `merchant` + `description` (e.g., `Swiggy` -> `Food & Dining`, `Uber` -> `Transport & Fuel`, `Blinkit` -> `Groceries`, `Apollo Pharmacy` -> `Healthcare & Pharmacy`) and were tagged `category_source = 'Rule-Based'`.
- **Remaining Uncategorised:** `12` genuinely ambiguous rows (e.g., `Local Vendor`, `Cash Withdrawal / Misc`) were assigned `category = 'Misc/Uncategorised'`, flagged with `is_uncategorised = 1`, and **retained** in the dataset (`₹6,661.12`, or `1.32%` of Gross Spend) so monthly totals reconcile 100% with the source CSV.

### Test Case B: Refund Entries
- **Detected & Retained:** `18` refund transactions totaling **`₹13,398.80`** (`2.65%` of Gross Spend).
- **Data Quality Issue Found:** Some refunds appeared with a negative amount (`-₹1,299.00`), while others (e.g., `IRCTC Cancelled Ticket Refund`) appeared with a **positive** amount alongside `transaction_type = 'Refund'`.
- **Design Decision:** Refunds are **never silently dropped**. All `18` rows are retained with `is_refund = 1`, `transaction_type = 'Refund'`, positive `abs_amount`, and negative `signed_amount` (`-abs_amount`). This allows **Gross Spend** (`₹504,846.57`), **Refund Total** (`₹13,398.80`), and **Net Spend** (`₹491,447.77`) to be audited independently and reconciled cleanly.

### Test Case C: Month-End Boundary Dates
- **Detected & Flagged:** `14` transactions fell on the exact calendar last day of a month (`month_end_flag = 1`), all occurring between `23:52:18` and `23:59:10` (`late_month_end_flag = 1`), totaling **`₹13,525.22`**.
- **Format & Timezone Handling:** Raw exports mixed `YYYY-MM-DD`, `DD-MM-YYYY`, and `YYYY/MM/DD` on month-end dates (e.g., `31-03-2026 23:58:41` and `2026/06/30 23:59:10`). Explicit format parsing without UTC timezone conversion guarantees that `2026-03-31 23:59:10` remains assigned to `2026-03` (not shifted into April).

---

## 4. Assumptions & Standardization Rules

1. **Budget Comparison Basis:** Budget Utilisation % and PL/SQL breach checks compare **Net Spend** (`SUM(signed_amount)`) against `allocated_budget` so cancelled/refunded orders do not trigger false budget breaches.
2. **Duplicate Definition:** Duplicate `transaction_id` values indicate repeated export pulls; the first occurrence is kept and subsequent duplicates are dropped (`6` removed).
3. **Spend Buckets:** Expenses are grouped into `Small (< ₹500)`, `Medium (₹500–₹2,000)`, and `Large (> ₹2,000)`; refunds are grouped separately as `Refund`.
