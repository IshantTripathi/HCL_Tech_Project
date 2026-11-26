# Insights Summary & Budgeting Recommendations

**Period Analyzed:** January 2026 – June 2026 (`478` valid transactions)  
**Overall Financial Summary:** Gross Spend **₹504,846.57** | Refunds **₹13,398.80** (`2.65%`) | Net Spend **₹491,447.77** | 6-Month Budget **₹502,800.00** (`97.74%` utilisation)

---

## Key Data-Backed Insights

1. **Top 3 Categories Drive 62.1% of Net Spending:**
   - **Shopping & Apparel** leads all categories at **₹119,560.52** (`24.3%` of net spend, `110.70%` budget utilisation), followed by **Rent & Housing** at **₹100,800.00** (`20.5%`, `96.00%` utilisation) and **Groceries** at **₹85,051.55** (`17.3%`, `94.50%` utilisation).
   - **Food & Dining** ranks 4th in value (**₹59,100.66**) but **1st in transaction frequency** (`135` transactions — nearly 28% of all entries), averaging frequent small-to-medium food delivery orders.

2. **Upward Spending Trajectory Peaked in May 2026 (`+42.8%` vs. January):**
   - Monthly net spend climbed steadily from **₹70,252.33** in `2026-01` (`83.83%` budget utilisation) to **₹75,760.42** (`2026-02`), **₹81,311.14** (`2026-03`), **₹82,785.32** (`2026-04`), and spiked to **₹100,312.79** in `2026-05` (**`119.70%` overall monthly breach**, `-₹16,512.79` variance), before moderating to **₹81,025.77** in `2026-06` (`96.69%`).

3. **17 Category-Level Budget Breaches Concentrated in Discretionary & Variable Categories:**
   - Out of `60` Month × Category budget cells, **`17` breached (`>100%`)**, **`16` triggered warnings (`85%–100%`)**, and **`27` stayed within budget (`<85%`)**.
   - The single largest breach occurred in **`2026-05` Shopping & Apparel** (**₹39,420.19** vs. ₹18,000 budget = **`219.00%`**), followed by **`2026-04` Transport & Fuel** (**₹14,490.54** vs. ₹8,500 = **`170.48%`**) and **`2026-02` Entertainment & Subscriptions** (**₹4,524.63** vs. ₹2,800 = **`161.59%`**).

4. **Food & Dining and Shopping Were the Only Categories Breaching Their 6-Month Cumulative Budgets:**
   - Across the entire 6-month window, **Shopping & Apparel** exceeded its cumulative ₹108,000 budget by **₹11,560.52** (`110.70%`) and **Food & Dining** exceeded its ₹57,000 budget by **₹2,100.66** (`103.69%`). All other 8 categories stayed under their 6-month cumulative budgets despite occasional single-month spikes.

5. **Refunds Meaningful Offset Gross Outflow in Shopping & Travel (`2.65%` Overall Refund Rate):**
   - `18` refund entries recovered **₹13,398.80**. Refunds were concentrated in **Shopping & Apparel** (**₹7,532.28**, reducing category gross spend by `5.9%`), **Transport & Fuel** (**₹3,859.10** from IRCTC cancellations), and **Food & Dining** (**₹2,007.42**). Evaluating budgets on **Net Spend** prevented artificial over-reporting of spend.

6. **UPI Dominates Transaction Volume While Net Banking Carries the Highest Ticket Size:**
   - **UPI** accounted for `231` of `460` expense transactions (`50.2%` of count) and **₹190,315.20** (`37.70%` of gross spend, avg ticket **₹823.88**).
   - **Net Banking** processed only `35` transactions (`7.6%` of count) but **₹129,909.34** (`25.73%` of spend, avg ticket **₹3,711.70**) due to monthly house rent and utility bills, while **Credit Card** accounted for `103` transactions (**₹107,191.98**, `21.23%`).

7. **Automated Keyword Categorisation Recovered 66.7% of Uncategorised Entries:**
   - Out of `36` raw transactions missing a valid category, regex keyword rules accurately classified `24` (`66.7%`), keeping uncategorised leakage down to **`12` entries (`₹6,661.12`, or `1.32%` of gross spend)**—well below the `5%` data-quality threshold.

8. **Month-End Late-Night Transactions Accounted for ₹13,525.22 Across 14 Entries:**
   - Every month included late-night transactions (`23:52–23:59`) on the calendar's final day (driven by Zomato late-night orders, Amazon flash sales, and Uber rides). Proper local-date parsing ensured zero month-bleed across `2026-01` through `2026-06`.

---

## Actionable Budgeting Recommendations

1. **Cap Discretionary Shopping via a Monthly Cooling-Off Rule:** Because `Shopping & Apparel` hit `219%` in May and breached in 3 of 6 months, split the ₹18,000 budget into `₹12,000` routine + `₹6,000` rollover sinking fund for big-ticket electronics/apparel.
2. **Switch Food Delivery from Impulsive Ordering to Weekly Meal Prep:** `Food & Dining` averaged `22.5` orders/month (`135` total). Cutting 4 delivery orders per month (~₹2,000/month) brings `Food & Dining` below its ₹9,500 budget (`~82%` utilisation).
3. **Set Mid-Month PL/SQL Warning Alerts at 80–85% Threshold:** Running `sp_check_monthly_budgets` on the 15th and 25th of each month catches `WARNING`-tier categories (like `Healthcare` and `Entertainment`) before they cross `100%`.
4. **Tag Cash & Misc UPI Transfers Weekly:** Reviewing the `2` ambiguous `Misc/Uncategorised` entries each week keeps uncategorised spend near `0%`.
5. **Leverage Credit Card / UPI Cashback Tracking:** Moving predictable recurring bills (`₹20,666.17` in utilities) onto auto-pay cashback cards can recover an estimated `1.5%–2%` annually alongside existing refund tracking.
