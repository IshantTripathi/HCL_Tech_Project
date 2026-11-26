"""
clean_data.py
-------------
Data Cleaning, Rule-Based Categorisation, Key Test-Case Handling,
Dimension Table Export, and Exploratory Data Analysis (EDA).

Inputs:
    - data/raw/expenses.csv
    - data/raw/monthly_budgets.csv

Outputs:
    - data/cleaned/expenses_cleaned.csv
    - data/cleaned/budgets_cleaned.csv
    - data/cleaned/dim_category.csv
    - data/cleaned/dim_date.csv
    - data/cleaned/dim_payment_mode.csv
    - data/cleaned/quarantined_rows.csv
    - reports/cleaning_metrics.json
    - reports/charts/*.png
"""

import json
import os
import re
import calendar
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
CLEAN_DIR = os.path.join(BASE_DIR, "data", "cleaned")
CHARTS_DIR = os.path.join(BASE_DIR, "reports", "charts")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

os.makedirs(CLEAN_DIR, exist_ok=True)
os.makedirs(CHARTS_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)

# Keyword rules for rule-based expense categorisation (order matters: more specific first)
KEYWORD_CATEGORY_RULES = [
    ("Rent & Housing", [r"\brent\b", r"\bmaintenance\b", r"\bsociety\b", r"\bplumb", r"\bsunrise apartments\b", r"\brwa\b"]),
    ("Groceries", [r"\bblinkit\b", r"\bbigbasket\b", r"\bdmart\b", r"\bmother dairy\b", r"\bgrocer", r"\bmilk\b", r"\bstaples\b"]),
    ("Food & Dining", [r"\bswiggy\b", r"\bzomato\b", r"\bdominos\b", r"\bcafe\b", r"\bcoffee\b", r"\bhaldiram", r"\bdinner\b", r"\blunch\b", r"\bsnack\b", r"\bpizza\b"]),
    ("Transport & Fuel", [r"\buber\b", r"\bola\b", r"\bmetro\b", r"\bpetrol\b", r"\bindianoil\b", r"\birctc\b", r"\bcab\b", r"\btrain\b", r"\bfuel\b", r"\bride\b"]),
    ("Utilities & Bills", [r"\bbses\b", r"\belectricity\b", r"\bairtel\b", r"\bjio\b", r"\bindane\b", r"\bgas\b", r"\brecharge\b", r"\bbroadband\b", r"\bwi-?fi\b"]),
    ("Healthcare & Pharmacy", [r"\bapollo\b", r"\b1mg\b", r"\bpharmacy\b", r"\bmedicine", r"\bpathlab", r"\bdiagnostic\b", r"\bclinic\b", r"\bpain relief\b"]),
    ("Shopping & Apparel", [r"\bamazon\b", r"\bflipkart\b", r"\bmyntra\b", r"\bajio\b", r"\bdecathlon\b", r"\bapparel\b", r"\bshopping\b", r"\belectronics\b"]),
    ("Entertainment & Subscriptions", [r"\bnetflix\b", r"\bspotify\b", r"\bbookmyshow\b", r"\bpvr\b", r"\bmovie\b", r"\bcinema\b", r"\bsteam\b"]),
    ("Education & Books", [r"\bcoursera\b", r"\budemy\b", r"\bcrossword\b", r"\bbook", r"\bcourse\b", r"\bstationery\b"]),
]

CANONICAL_PAYMENT_MODES = {
    "upi": "UPI",
    "credit card": "Credit Card",
    "debit card": "Debit Card",
    "net banking": "Net Banking",
    "cash": "Cash",
}

CANONICAL_CATEGORIES = {
    "rent & housing": "Rent & Housing",
    "groceries": "Groceries",
    "food & dining": "Food & Dining",
    "transport & fuel": "Transport & Fuel",
    "utilities & bills": "Utilities & Bills",
    "shopping & apparel": "Shopping & Apparel",
    "healthcare & pharmacy": "Healthcare & Pharmacy",
    "entertainment & subscriptions": "Entertainment & Subscriptions",
    "education & books": "Education & Books",
    "misc/uncategorised": "Misc/Uncategorised",
}


def clean_whitespace_and_case(val) -> str:
    if pd.isna(val):
        return ""
    return re.sub(r"\s+", " ", str(val).strip())


def parse_mixed_date(date_val):
    """Parse dates across YYYY-MM-DD, DD-MM-YYYY, and YYYY/MM/DD without shifting months."""
    if pd.isna(date_val):
        return pd.NaT
    s = str(date_val).strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d", "%d/%m/%Y"):
        try:
            return pd.to_datetime(s, format=fmt)
        except ValueError:
            continue
    return pd.to_datetime(s, errors="coerce")


def rule_based_category(merchant: str, description: str) -> str:
    """Match merchant + description text against keyword patterns."""
    combined = f"{merchant} {description}".lower()
    for category, patterns in KEYWORD_CATEGORY_RULES:
        for pat in patterns:
            if re.search(pat, combined):
                return category
    return "Misc/Uncategorised"


def assign_spend_bucket(row) -> str:
    if row["is_refund"] == 1:
        return "Refund"
    amt = row["abs_amount"]
    if amt < 500:
        return "Small (< ₹500)"
    elif amt <= 2000:
        return "Medium (₹500–₹2,000)"
    return "Large (> ₹2,000)"


def run_cleaning():
    raw_exp_path = os.path.join(RAW_DIR, "expenses.csv")
    raw_bud_path = os.path.join(RAW_DIR, "monthly_budgets.csv")

    df_raw = pd.read_csv(raw_exp_path, dtype=str, keep_default_na=False)
    bud_raw = pd.read_csv(raw_bud_path)

    print("=" * 70)
    print("STEP 3: DATA INSPECTION (RAW DATASET)")
    print("=" * 70)
    print(f"Raw expenses shape : {df_raw.shape}")
    print(f"Raw budgets shape  : {bud_raw.shape}")
    print("\nRaw Dtypes:")
    print(df_raw.dtypes)

    # Convert blanks in raw to NaN temporarily for accurate null audit
    df_null_audit = df_raw.replace({"": np.nan, "N/A": np.nan, "NA": np.nan, "null": np.nan})
    nulls_before = df_null_audit.isna().sum().to_dict()
    print("\nNull / Blank Counts (Before Cleaning):")
    for col, cnt in nulls_before.items():
        print(f"  {col:<20}: {cnt}")

    df = df_raw.copy()
    raw_row_count = len(df)

    # 1. Remove exact duplicates (by transaction_id after trimming)
    df["transaction_id"] = df["transaction_id"].apply(clean_whitespace_and_case)
    exact_dup_mask = df.duplicated(subset=["transaction_id"], keep="first")
    duplicates_removed = int(exact_dup_mask.sum())
    df = df[~exact_dup_mask].copy()
    print(f"\nExact duplicate rows removed: {duplicates_removed}")

    # 2. Parse numeric amount & transaction_date; quarantine invalid rows
    df["amount_num"] = pd.to_numeric(df["amount"], errors="coerce")
    df["parsed_date"] = df["transaction_date"].apply(parse_mixed_date)

    invalid_mask = (
        df["amount_num"].isna()
        | (df["amount_num"] == 0)
        | df["parsed_date"].isna()
    )
    quarantined_df = df[invalid_mask].copy()
    invalid_rows_removed = int(invalid_mask.sum())
    quarantined_df.to_csv(os.path.join(CLEAN_DIR, "quarantined_rows.csv"), index=False)
    df = df[~invalid_mask].copy()
    print(f"Invalid/corrupted rows quarantined: {invalid_rows_removed}")

    # 3. Standardize text casing & whitespace
    df["merchant"] = df["merchant"].apply(clean_whitespace_and_case).str.title()
    df["description"] = df["description"].apply(clean_whitespace_and_case)
    df["notes"] = df["notes"].apply(clean_whitespace_and_case)
    df["currency"] = df["currency"].apply(clean_whitespace_and_case).str.upper()

    df["payment_mode_clean"] = (
        df["payment_mode"]
        .apply(lambda x: clean_whitespace_and_case(x).lower())
        .map(CANONICAL_PAYMENT_MODES)
        .fillna("Other")
    )
    df["payment_mode"] = df["payment_mode_clean"]
    df = df.drop(columns=["payment_mode_clean"])

    # 4. KEY TEST CASE B: Refund entries (negative amount OR transaction_type == 'Refund')
    df["raw_txn_type"] = df["transaction_type"].apply(clean_whitespace_and_case).str.lower()
    df["is_refund"] = np.where(
        (df["amount_num"] < 0)
        | (df["raw_txn_type"] == "refund")
        | (df["description"].str.lower().str.contains("refund", na=False)),
        1,
        0,
    )
    # Normalize sign: Expense -> positive (+), Refund -> negative (-) in signed_amount, positive abs_amount
    df["abs_amount"] = df["amount_num"].abs().round(2)
    df["signed_amount"] = np.where(df["is_refund"] == 1, -df["abs_amount"], df["abs_amount"]).round(2)
    df["transaction_type"] = np.where(df["is_refund"] == 1, "Refund", "Expense")

    refund_count = int((df["is_refund"] == 1).sum())
    refund_total = round(float(df.loc[df["is_refund"] == 1, "abs_amount"].sum()), 2)
    print(f"Refund entries detected & retained: {refund_count} (Total Refund Value: ₹{refund_total:,.2f})")

    # 5. KEY TEST CASE A: Uncategorised expenses & rule-based categorisation
    raw_cat_norm = df["category"].apply(lambda x: clean_whitespace_and_case(x).lower())
    missing_cat_mask = raw_cat_norm.isin(["", "uncategorised", "uncategorized", "n/a", "na", "none", "null"])
    initial_uncat_count = int(missing_cat_mask.sum())

    # Map valid categories cleanly
    mapped_cat = raw_cat_norm.map(CANONICAL_CATEGORIES)

    # Apply keyword rules where missing/uncategorised
    auto_cat = df.apply(lambda r: rule_based_category(r["merchant"], r["description"]), axis=1)
    df["category_source"] = np.where(~missing_cat_mask, "Source", np.where(auto_cat != "Misc/Uncategorised", "Rule-Based", "Fallback-Uncategorised"))
    df["category"] = np.where(missing_cat_mask, auto_cat, mapped_cat.fillna("Misc/Uncategorised"))
    df["is_uncategorised"] = np.where(df["category"] == "Misc/Uncategorised", 1, 0)

    auto_categorised_count = int((df["category_source"] == "Rule-Based").sum())
    remaining_uncat_count = int((df["is_uncategorised"] == 1).sum())
    remaining_uncat_amount = round(float(df.loc[df["is_uncategorised"] == 1, "signed_amount"].sum()), 2)
    print(f"Initial uncategorised rows        : {initial_uncat_count}")
    print(f"Auto-categorised via keyword rules: {auto_categorised_count}")
    print(f"Remaining 'Misc/Uncategorised'    : {remaining_uncat_count} (Amount: ₹{remaining_uncat_amount:,.2f})")

    # 6. KEY TEST CASE C: Month-end boundary dates
    df["transaction_time"] = df["transaction_time"].apply(clean_whitespace_and_case)
    df["txn_datetime"] = pd.to_datetime(
        df["parsed_date"].dt.strftime("%Y-%m-%d") + " " + df["transaction_time"],
        format="%Y-%m-%d %H:%M:%S",
        errors="coerce",
    )
    df["year"] = df["parsed_date"].dt.year.astype(int)
    df["month"] = df["parsed_date"].dt.month.astype(int)
    df["day"] = df["parsed_date"].dt.day.astype(int)
    df["month_key"] = df["parsed_date"].dt.strftime("%Y-%m")
    df["month_name"] = df["parsed_date"].dt.strftime("%b %Y")
    df["day_of_week"] = df["parsed_date"].dt.day_name()

    # Check if transaction falls on calendar last day of its month
    df["days_in_month"] = df.apply(lambda r: calendar.monthrange(r["year"], r["month"])[1], axis=1)
    df["txn_hour"] = df["txn_datetime"].dt.hour.fillna(0).astype(int)
    df["month_end_flag"] = np.where(df["day"] == df["days_in_month"], 1, 0)
    df["late_month_end_flag"] = np.where((df["month_end_flag"] == 1) & (df["txn_hour"] >= 23), 1, 0)

    month_end_count = int((df["month_end_flag"] == 1).sum())
    late_month_end_count = int((df["late_month_end_flag"] == 1).sum())
    month_end_amount = round(float(df.loc[df["month_end_flag"] == 1, "signed_amount"].sum()), 2)
    print(f"Month-end boundary rows (last day): {month_end_count} (Late >=23:00: {late_month_end_count}, Net Amount: ₹{month_end_amount:,.2f})")

    # 7. Derived columns & surrogate keys for Star Schema
    df["spend_bucket"] = df.apply(assign_spend_bucket, axis=1)
    df["date_key"] = df["parsed_date"].dt.strftime("%Y%m%d").astype(int)
    df["transaction_date_iso"] = df["parsed_date"].dt.strftime("%Y-%m-%d")

    # Sort chronologically by date and transaction_id
    df = df.sort_values(["parsed_date", "transaction_time", "transaction_id"]).reset_index(drop=True)

    # Clean budgets dataset
    bud = bud_raw.copy()
    bud["category"] = bud["category"].apply(lambda x: clean_whitespace_and_case(x).lower()).map(CANONICAL_CATEGORIES)
    bud["month_key"] = bud["month_key"].astype(str).str.strip()
    bud["allocated_budget"] = bud["allocated_budget"].astype(float).round(2)

    # Dimension Tables
    dim_category = pd.DataFrame({
        "category_id": range(1, len(CANONICAL_CATEGORIES) + 1),
        "category_name": list(CANONICAL_CATEGORIES.values()),
        "category_group": [
            "Essential Fixed", "Essential Living", "Lifestyle & Dining",
            "Commute & Travel", "Essential Bills", "Discretionary Shopping",
            "Health & Wellness", "Leisure & Media", "Personal Growth", "Unclassified"
        ],
    })

    dim_payment_mode = pd.DataFrame({
        "payment_mode_id": range(1, len(CANONICAL_PAYMENT_MODES) + 1),
        "payment_mode_name": list(CANONICAL_PAYMENT_MODES.values()),
        "channel_type": ["Digital Instant", "Credit", "Debit", "Bank Transfer", "Physical Cash"],
    })

    # Complete calendar dim_date covering 2026-01-01 to 2026-06-30
    all_dates = pd.date_range("2026-01-01", "2026-06-30", freq="D")
    dim_date = pd.DataFrame({
        "date_key": all_dates.strftime("%Y%m%d").astype(int),
        "full_date": all_dates.strftime("%Y-%m-%d"),
        "year": all_dates.year,
        "quarter": all_dates.quarter,
        "month": all_dates.month,
        "month_key": all_dates.strftime("%Y-%m"),
        "month_name": all_dates.strftime("%b %Y"),
        "month_short": all_dates.strftime("%b"),
        "day": all_dates.day,
        "day_of_week": all_dates.day_name(),
        "is_weekend": np.where(all_dates.day_of_week >= 5, 1, 0),
        "is_month_end": np.where(all_dates.is_month_end, 1, 0),
    })

    # Attach FK IDs to cleaned fact tables for direct Oracle / Power BI convenience
    cat_map = dict(zip(dim_category["category_name"], dim_category["category_id"]))
    mode_map = dict(zip(dim_payment_mode["payment_mode_name"], dim_payment_mode["payment_mode_id"]))

    df["category_id"] = df["category"].map(cat_map)
    df["payment_mode_id"] = df["payment_mode"].map(mode_map)
    bud["category_id"] = bud["category"].map(cat_map)

    # Select clean output columns
    exp_cols = [
        "transaction_id", "date_key", "transaction_date_iso", "transaction_time",
        "year", "month", "month_key", "month_name", "day_of_week",
        "category_id", "category", "category_source", "is_uncategorised",
        "payment_mode_id", "payment_mode",
        "merchant", "description", "transaction_type", "is_refund",
        "abs_amount", "signed_amount", "spend_bucket",
        "month_end_flag", "late_month_end_flag", "currency", "notes"
    ]
    df_clean = df[exp_cols].copy()

    # Save cleaned CSVs
    df_clean.to_csv(os.path.join(CLEAN_DIR, "expenses_cleaned.csv"), index=False)
    bud.to_csv(os.path.join(CLEAN_DIR, "budgets_cleaned.csv"), index=False)
    dim_category.to_csv(os.path.join(CLEAN_DIR, "dim_category.csv"), index=False)
    dim_date.to_csv(os.path.join(CLEAN_DIR, "dim_date.csv"), index=False)
    dim_payment_mode.to_csv(os.path.join(CLEAN_DIR, "dim_payment_mode.csv"), index=False)

    # Summary KPIs & Reconciliation Metrics
    gross_spend = round(float(df_clean.loc[df_clean["is_refund"] == 0, "abs_amount"].sum()), 2)
    net_spend = round(float(df_clean["signed_amount"].sum()), 2)
    total_budget = round(float(bud["allocated_budget"].sum()), 2)
    refund_rate_pct = round((refund_total / gross_spend) * 100, 2) if gross_spend else 0.0
    uncat_spend_pct = round((remaining_uncat_amount / gross_spend) * 100, 2) if gross_spend else 0.0

    # Monthly summary table
    monthly_exp = df_clean.groupby("month_key").agg(
        txn_count=("transaction_id", "count"),
        gross_spend=("abs_amount", lambda s: round(float(s[df_clean.loc[s.index, "is_refund"] == 0].sum()), 2)),
        refund_total=("abs_amount", lambda s: round(float(s[df_clean.loc[s.index, "is_refund"] == 1].sum()), 2)),
        net_spend=("signed_amount", lambda s: round(float(s.sum()), 2)),
    ).reset_index()
    monthly_bud = bud.groupby("month_key")["allocated_budget"].sum().reset_index()
    monthly_summary = monthly_exp.merge(monthly_bud, on="month_key", how="left")
    monthly_summary["variance"] = (monthly_summary["allocated_budget"] - monthly_summary["net_spend"]).round(2)
    monthly_summary["utilisation_pct"] = ((monthly_summary["net_spend"] / monthly_summary["allocated_budget"]) * 100).round(2)

    # Category summary
    cat_exp = df_clean.groupby("category").agg(
        txn_count=("transaction_id", "count"),
        gross_spend=("abs_amount", lambda s: round(float(s[df_clean.loc[s.index, "is_refund"] == 0].sum()), 2)),
        refund_total=("abs_amount", lambda s: round(float(s[df_clean.loc[s.index, "is_refund"] == 1].sum()), 2)),
        net_spend=("signed_amount", lambda s: round(float(s.sum()), 2)),
    ).reset_index()
    cat_bud = bud.groupby("category")["allocated_budget"].sum().reset_index()
    cat_summary = cat_exp.merge(cat_bud, on="category", how="left")
    cat_summary["utilisation_pct"] = ((cat_summary["net_spend"] / cat_summary["allocated_budget"]) * 100).round(2)

    # Monthly x Category breaches
    mc_exp = df_clean.groupby(["month_key", "category"])["signed_amount"].sum().reset_index(name="net_spend")
    mc_merged = bud.merge(mc_exp, on=["month_key", "category"], how="left")
    mc_merged["net_spend"] = mc_merged["net_spend"].fillna(0.0).round(2)
    mc_merged["utilisation_pct"] = ((mc_merged["net_spend"] / mc_merged["allocated_budget"]) * 100).round(2)
    mc_merged["status"] = np.where(
        mc_merged["net_spend"] > mc_merged["allocated_budget"], "BREACH",
        np.where(mc_merged["utilisation_pct"] >= 85.0, "WARNING", "OK")
    )

    metrics = {
        "raw_row_count": raw_row_count,
        "cleaned_row_count": len(df_clean),
        "duplicates_removed": duplicates_removed,
        "invalid_rows_removed": invalid_rows_removed,
        "nulls_before_cleaning": nulls_before,
        "nulls_after_cleaning": {k: int(v) for k, v in df_clean.isna().sum().items()},
        "test_cases": {
            "initial_uncategorised_count": initial_uncat_count,
            "auto_categorised_count": auto_categorised_count,
            "remaining_uncategorised_count": remaining_uncat_count,
            "remaining_uncategorised_amount": remaining_uncat_amount,
            "uncategorised_spend_pct": uncat_spend_pct,
            "refund_count": refund_count,
            "refund_total": refund_total,
            "refund_rate_pct": refund_rate_pct,
            "month_end_boundary_count": month_end_count,
            "late_month_end_boundary_count": late_month_end_count,
            "month_end_boundary_net_amount": month_end_amount,
        },
        "overall_kpis": {
            "gross_spend": gross_spend,
            "refund_total": refund_total,
            "net_spend": net_spend,
            "total_budget": total_budget,
            "overall_variance": round(total_budget - net_spend, 2),
            "overall_utilisation_pct": round((net_spend / total_budget) * 100, 2),
            "breach_count_month_category": int((mc_merged["status"] == "BREACH").sum()),
            "warning_count_month_category": int((mc_merged["status"] == "WARNING").sum()),
        },
        "monthly_summary": monthly_summary.to_dict(orient="records"),
        "category_summary": cat_summary.sort_values("net_spend", ascending=False).to_dict(orient="records"),
        "breaches": mc_merged[mc_merged["status"] == "BREACH"].sort_values("utilisation_pct", ascending=False).to_dict(orient="records"),
    }

    with open(os.path.join(REPORTS_DIR, "cleaning_metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print("\n" + "=" * 70)
    print("BEFORE vs AFTER CLEANING SUMMARY")
    print("=" * 70)
    print(f"Rows Before Cleaning   : {raw_row_count}")
    print(f"Duplicates Removed     : {duplicates_removed}")
    print(f"Invalid Rows Removed   : {invalid_rows_removed}")
    print(f"Rows After Cleaning    : {len(df_clean)}  (Check: {raw_row_count} - {duplicates_removed} - {invalid_rows_removed} = {raw_row_count - duplicates_removed - invalid_rows_removed})")
    print(f"Gross Spend            : ₹{gross_spend:,.2f}")
    print(f"Refund Total           : ₹{refund_total:,.2f} ({refund_rate_pct}% of Gross)")
    print(f"Net Spend              : ₹{net_spend:,.2f}")
    print(f"Total 6-Month Budget   : ₹{total_budget:,.2f} (Utilisation: {metrics['overall_kpis']['overall_utilisation_pct']}%)")
    print(f"Month-Category Breaches: {metrics['overall_kpis']['breach_count_month_category']}")

    # Generate EDA Charts
    generate_eda_charts(df_clean, monthly_summary, cat_summary, mc_merged)
    print("\nSaved cleaned datasets to /data/cleaned and charts to /reports/charts.")


def generate_eda_charts(df_clean, monthly_summary, cat_summary, mc_merged):
    sns.set_theme(style="whitegrid", palette="Set2")

    # 1. Monthly Gross vs Net Spend + Budget Line
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(monthly_summary))
    w = 0.35
    ax.bar(x - w/2, monthly_summary["gross_spend"], width=w, label="Gross Spend (₹)", color="#4C72B0")
    ax.bar(x + w/2, monthly_summary["net_spend"], width=w, label="Net Spend (₹)", color="#55A868")
    ax.plot(x, monthly_summary["allocated_budget"], color="#C44E52", marker="o", linewidth=2.2, linestyle="--", label="Monthly Budget (₹)")
    ax.set_xticks(x)
    ax.set_xticklabels(monthly_summary["month_key"])
    ax.set_title("Monthly Gross Spend vs. Net Spend vs. Budget (Jan–Jun 2026)", fontsize=13, fontweight="bold")
    ax.set_ylabel("Amount (INR ₹)")
    ax.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "01_monthly_gross_vs_net_spend.png"), dpi=150)
    plt.close()

    # 2. Category Net Spend Horizontal Bar
    cat_sorted = cat_summary.sort_values("net_spend", ascending=True)
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(cat_sorted["category"], cat_sorted["net_spend"], color="#4C72B0")
    ax.set_title("6-Month Net Spend by Category", fontsize=13, fontweight="bold")
    ax.set_xlabel("Net Spend (INR ₹)")
    for bar in bars:
        val = bar.get_width()
        ax.text(val + 500, bar.get_y() + bar.get_height()/2, f"₹{val:,.0f}", va="center", fontsize=9)
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "02_category_spend_breakdown.png"), dpi=150)
    plt.close()

    # 3. Budget Utilisation Heatmap (Month x Category)
    pivot_util = mc_merged.pivot(index="category", columns="month_key", values="utilisation_pct")
    fig, ax = plt.subplots(figsize=(11, 6))
    sns.heatmap(pivot_util, annot=True, fmt=".1f", cmap="RdYlGn_r", center=95, linewidths=0.5, ax=ax)
    ax.set_title("Budget Utilisation (%) Heatmap by Category & Month (>100% = Breach)", fontsize=13, fontweight="bold")
    ax.set_xlabel("Month")
    ax.set_ylabel("Category")
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "03_budget_utilisation_heatmap.png"), dpi=150)
    plt.close()

    # 4. Payment Mode Distribution (Gross Expense Transactions)
    exp_only = df_clean[df_clean["is_refund"] == 0]
    mode_sum = exp_only.groupby("payment_mode")["abs_amount"].sum().sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.pie(mode_sum.values, labels=mode_sum.index, autopct="%1.1f%%", startangle=140)
    ax.set_title("Gross Expense Share by Payment Mode", fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "04_payment_mode_distribution.png"), dpi=150)
    plt.close()

    # 5. Day of Week Spending Pattern
    dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    dow_sum = exp_only.groupby("day_of_week")["abs_amount"].sum().reindex(dow_order)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    sns.barplot(x=dow_sum.index, y=dow_sum.values, hue=dow_sum.index, legend=False, palette="viridis", ax=ax)
    ax.set_title("Gross Spend by Day of Week", fontsize=13, fontweight="bold")
    ax.set_ylabel("Gross Spend (INR ₹)")
    ax.set_xlabel("")
    plt.xticks(rotation=20)
    plt.tight_layout()
    plt.savefig(os.path.join(CHARTS_DIR, "05_day_of_week_spend.png"), dpi=150)
    plt.close()


if __name__ == "__main__":
    run_cleaning()
