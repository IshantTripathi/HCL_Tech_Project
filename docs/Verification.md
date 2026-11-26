# Cross-Tool & Manual Verification Report

**Objective:** Reconcile monthly totals across the **Source CSV** (`data/raw/expenses.csv`), **Python (`pandas`)** (`data/cleaned/expenses_cleaned.csv`), **Oracle SQL Views/Queries** (`sql/03_queries.sql`, `sql/04_views.sql`), **Power BI DAX**, and a **Manual Hand Calculation** on a sample set.

---

## 1. Monthly Reconciliation Across All Tools (3 Selected Months)

We selected **January 2026 (`2026-01`)**, **March 2026 (`2026-03`)**, and **May 2026 (`2026-05`)** for full cross-tool reconciliation:

| Month | Metric | Source CSV (Valid Deduped)* | Python (`pandas`) | Oracle SQL (`vw_monthly_spend_trend`) | Power BI DAX (`[Total Spend]`, `[Refund Total]`, `[Net Spend]`) | Match Status |
|---|---|---:|---:|---:|---:|---|
| **2026-01** | Gross Spend | ₹72,638.86 | ₹72,638.86 | ₹72,638.86 | ₹72,638.86 | **MATCH** |
| **2026-01** | Refund Total | ₹2,386.53 | ₹2,386.53 | ₹2,386.53 | ₹2,386.53 | **MATCH** |
| **2026-01** | **Net Spend** | **₹70,252.33** | **₹70,252.33** | **₹70,252.33** | **₹70,252.33** | **EXACT MATCH** |
| **2026-03** | Gross Spend | ₹83,422.81 | ₹83,422.81 | ₹83,422.81 | ₹83,422.81 | **MATCH** |
| **2026-03** | Refund Total | ₹2,111.67 | ₹2,111.67 | ₹2,111.67 | ₹2,111.67 | **MATCH** |
| **2026-03** | **Net Spend** | **₹81,311.14** | **₹81,311.14** | **₹81,311.14** | **₹81,311.14** | **EXACT MATCH** |
| **2026-05** | Gross Spend | ₹102,459.67 | ₹102,459.67 | ₹102,459.67 | ₹102,459.67 | **MATCH** |
| **2026-05** | Refund Total | ₹2,146.88 | ₹2,146.88 | ₹2,146.88 | ₹2,146.88 | **MATCH** |
| **2026-05** | **Net Spend** | **₹100,312.79** | **₹100,312.79** | **₹100,312.79** | **₹100,312.79** | **EXACT MATCH** |

*\*Source CSV totals exclude the `6` exact duplicate rows and `3` corrupted/quarantined rows (`TXN-9901` null amount, `TXN-9902` invalid date, `TXN-9903` zero-amount ping) documented in `docs/Data_Quality_Report.md`.*

### Full 6-Month Accounting Identity Check
$$\text{Gross Spend} - \text{Refund Total} = ₹504,846.57 - ₹13,398.80 = ₹491,447.77 = \text{Net Spend}$$

---

## 2. Explaining Apparent Differences (Gross vs. Net & Raw vs. Cleaned)

When reconciling raw bank exports against BI dashboards, two apparent differences can occur if not documented:
1. **Gross Spend vs. Net Spend:** In March 2026, total purchases (`is_refund = 0`) equal **₹83,422.81**, while 3 refunds reduce actual cash outflow by **₹2,111.67**, leaving Net Spend at **₹81,311.14**. Both measures are explicitly surfaced in SQL views (`gross_spend`, `refund_total`, `net_spend`) and Power BI KPI cards.
2. **Positive-Signed Refund Quirk in Raw CSV:** Raw row `TXN-1236` (`IRCTC Cancelled Ticket Refund`) had `+620.78` in `amount` with `transaction_type = 'Refund'`. A naive `SUM(amount)` on the raw CSV would *add* `₹620.78` instead of subtracting it. Our Python cleaning standardizes `signed_amount = -620.78` so SQL and Power BI calculate Net Spend accurately.
3. **Quarantined Invalid Row (`TXN-9902`):** Had `amount = 540.00` with `transaction_date = 'INVALID_DATE'`. Because it cannot be assigned to any month, it is excluded from monthly fact tables and logged in `data/cleaned/quarantined_rows.csv`.

---

## 3. Manual Hand-Calculation Walkthrough (Sample Sets)

### Sample A: March 2026 (`2026-03`) Refunds
| `transaction_id` | Date | Category | Merchant | `abs_amount` | `signed_amount` |
|---|---|---|---|---:|---:|
| `TXN-1236` | `2026-03-16` | Transport & Fuel | Irctc | ₹620.78 | -₹620.78 |
| `TXN-1234` | `2026-03-18` | Shopping & Apparel | Amazon India | ₹1,145.97 | -₹1,145.97 |
| `TXN-1235` | `2026-03-23` | Food & Dining | Swiggy | ₹344.92 | -₹344.92 |

**Manual Sum:** `620.78 + 1145.97 + 344.92 = ₹2,111.67` -> Matches `2026-03` Refund Total in Python (`₹2,111.67`) and SQL (`₹2,111.67`)!

### Sample B: March 2026 (`2026-03`) Month-End Boundary Transactions
| `transaction_id` | Date | Time | Category | Merchant | `signed_amount` |
|---|---|---|---|---|---:|
| `TXN-1237` | `2026-03-31` | `23:52:18` | Food & Dining | Zomato | ₹514.60 |
| `TXN-1238` | `2026-03-31` | `23:58:41` | Shopping & Apparel | Amazon India | ₹1,608.67 |
| `TXN-1239` | `2026-03-31` | `23:59:10` | Transport & Fuel | Uber | ₹407.24 |

**Manual Sum:** `514.60 + 1608.67 + 407.24 = ₹2,530.51` -> All 3 are correctly assigned to `2026-03` despite `23:52–23:59` timestamps and mixed date formats (`31-03-2026`, `2026/03/31`).

### Sample C: January 2026 (`2026-01`) `Misc/Uncategorised` Transactions
| `transaction_id` | Date | Category | Merchant | `signed_amount` |
|---|---|---|---|---:|
| `TXN-1070` | `2026-01-10` | Misc/Uncategorised | Local Vendor | ₹513.58 |
| `TXN-1071` | `2026-01-23` | Misc/Uncategorised | Cash Withdrawal / Misc | ₹710.79 |

**Manual Sum:** `513.58 + 710.79 = ₹1,224.37` -> Matches Python & SQL `Misc/Uncategorised` total for `2026-01`.
