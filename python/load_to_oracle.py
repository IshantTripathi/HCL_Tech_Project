"""
load_to_oracle.py
-----------------
Loads the cleaned Star Schema CSV files from /data/cleaned/ into Oracle Database
using `oracledb` (thin mode - no Instant Client required).

Can also export an executable SQL INSERT script (`sql/02_load_inserts.sql`)
using `--export-sql-only` if Oracle is not running locally yet.

Usage:
    # 1. Load directly into Oracle XE (Docker: gvenzl/oracle-xe):
    python python/load_to_oracle.py --host localhost --port 1521 --service XEPDB1 --user SYSTEM --password OraclePassword123

    # 2. Export pure SQL INSERT statements without connecting to Oracle:
    python python/load_to_oracle.py --export-sql-only
"""

import argparse
import os
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLEAN_DIR = os.path.join(BASE_DIR, "data", "cleaned")
SQL_DIR = os.path.join(BASE_DIR, "sql")


def sql_str(val) -> str:
    if pd.isna(val) or val == "":
        return "NULL"
    escaped = str(val).replace("'", "''")
    return f"'{escaped}'"


def export_sql_inserts():
    """Generate sql/02_load_inserts.sql from cleaned CSVs for manual SQL*Plus/SQLcl execution."""
    dim_cat = pd.read_csv(os.path.join(CLEAN_DIR, "dim_category.csv"))
    dim_mode = pd.read_csv(os.path.join(CLEAN_DIR, "dim_payment_mode.csv"))
    dim_date = pd.read_csv(os.path.join(CLEAN_DIR, "dim_date.csv"))
    fact_bud = pd.read_csv(os.path.join(CLEAN_DIR, "budgets_cleaned.csv"))
    fact_exp = pd.read_csv(os.path.join(CLEAN_DIR, "expenses_cleaned.csv"))

    out_path = os.path.join(SQL_DIR, "02_load_inserts.sql")
    lines = [
        "-- Auto-generated INSERT statements from /data/cleaned/*.csv",
        "-- Run after sql/01_ddl.sql",
        "SET DEFINE OFF;",
        "",
        "-- DIM_CATEGORY",
    ]
    for _, r in dim_cat.iterrows():
        lines.append(
            f"INSERT INTO DIM_CATEGORY (category_id, category_name, category_group) "
            f"VALUES ({int(r['category_id'])}, {sql_str(r['category_name'])}, {sql_str(r['category_group'])});"
        )

    lines.append("\n-- DIM_PAYMENT_MODE")
    for _, r in dim_mode.iterrows():
        lines.append(
            f"INSERT INTO DIM_PAYMENT_MODE (payment_mode_id, payment_mode_name, channel_type) "
            f"VALUES ({int(r['payment_mode_id'])}, {sql_str(r['payment_mode_name'])}, {sql_str(r['channel_type'])});"
        )

    lines.append("\n-- DIM_DATE")
    for _, r in dim_date.iterrows():
        lines.append(
            f"INSERT INTO DIM_DATE (date_key, full_date, year, quarter, month, month_key, month_name, month_short, day, day_of_week, is_weekend, is_month_end) "
            f"VALUES ({int(r['date_key'])}, DATE {sql_str(r['full_date'])}, {int(r['year'])}, {int(r['quarter'])}, "
            f"{int(r['month'])}, {sql_str(r['month_key'])}, {sql_str(r['month_name'])}, {sql_str(r['month_short'])}, "
            f"{int(r['day'])}, {sql_str(r['day_of_week'])}, {int(r['is_weekend'])}, {int(r['is_month_end'])});"
        )

    lines.append("\n-- FACT_BUDGET")
    for _, r in fact_bud.iterrows():
        lines.append(
            f"INSERT INTO FACT_BUDGET (year, month, month_key, category_id, allocated_budget, warning_threshold_pct, currency) "
            f"VALUES ({int(r['year'])}, {int(r['month'])}, {sql_str(r['month_key'])}, {int(r['category_id'])}, "
            f"{float(r['allocated_budget']):.2f}, {float(r['warning_threshold_pct']):.2f}, {sql_str(r['currency'])});"
        )

    lines.append("\n-- FACT_EXPENSES")
    for _, r in fact_exp.iterrows():
        lines.append(
            f"INSERT INTO FACT_EXPENSES (transaction_id, date_key, category_id, payment_mode_id, transaction_time, "
            f"merchant, description, transaction_type, is_refund, is_uncategorised, category_source, "
            f"abs_amount, signed_amount, spend_bucket, month_end_flag, late_month_end_flag, currency, notes) "
            f"VALUES ({sql_str(r['transaction_id'])}, {int(r['date_key'])}, {int(r['category_id'])}, {int(r['payment_mode_id'])}, "
            f"{sql_str(r['transaction_time'])}, {sql_str(r['merchant'])}, {sql_str(r['description'])}, {sql_str(r['transaction_type'])}, "
            f"{int(r['is_refund'])}, {int(r['is_uncategorised'])}, {sql_str(r['category_source'])}, "
            f"{float(r['abs_amount']):.2f}, {float(r['signed_amount']):.2f}, {sql_str(r['spend_bucket'])}, "
            f"{int(r['month_end_flag'])}, {int(r['late_month_end_flag'])}, {sql_str(r['currency'])}, {sql_str(r['notes'])});"
        )

    lines.append("\nCOMMIT;")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"Exported SQL INSERT script: {out_path} ({len(fact_exp)} expenses, {len(fact_bud)} budgets)")


def load_via_oracledb(host: str, port: int, service: str, user: str, password: str):
    """Connect to Oracle using `oracledb` and bulk-insert all Star Schema tables."""
    import oracledb

    dsn = f"{host}:{port}/{service}"
    print(f"Connecting to Oracle at {dsn} as {user}...")

    dim_cat = pd.read_csv(os.path.join(CLEAN_DIR, "dim_category.csv"))
    dim_mode = pd.read_csv(os.path.join(CLEAN_DIR, "dim_payment_mode.csv"))
    dim_date = pd.read_csv(os.path.join(CLEAN_DIR, "dim_date.csv"))
    fact_bud = pd.read_csv(os.path.join(CLEAN_DIR, "budgets_cleaned.csv"))
    fact_exp = pd.read_csv(os.path.join(CLEAN_DIR, "expenses_cleaned.csv")).fillna("")

    with oracledb.connect(user=user, password=password, dsn=dsn) as conn:
        with conn.cursor() as cur:
            # Clear child tables before parent tables for idempotent reloads
            for tbl in ["BUDGET_ALERT_LOG", "FACT_EXPENSES", "FACT_BUDGET", "DIM_DATE", "DIM_PAYMENT_MODE", "DIM_CATEGORY"]:
                cur.execute(f"DELETE FROM {tbl}")

            cur.executemany(
                "INSERT INTO DIM_CATEGORY (category_id, category_name, category_group) VALUES (:1, :2, :3)",
                [(int(r.category_id), r.category_name, r.category_group) for r in dim_cat.itertuples()],
            )
            cur.executemany(
                "INSERT INTO DIM_PAYMENT_MODE (payment_mode_id, payment_mode_name, channel_type) VALUES (:1, :2, :3)",
                [(int(r.payment_mode_id), r.payment_mode_name, r.channel_type) for r in dim_mode.itertuples()],
            )
            cur.executemany(
                """INSERT INTO DIM_DATE
                   (date_key, full_date, year, quarter, month, month_key, month_name, month_short, day, day_of_week, is_weekend, is_month_end)
                   VALUES (:1, TO_DATE(:2, 'YYYY-MM-DD'), :3, :4, :5, :6, :7, :8, :9, :10, :11, :12)""",
                [
                    (
                        int(r.date_key), r.full_date, int(r.year), int(r.quarter),
                        int(r.month), r.month_key, r.month_name, r.month_short,
                        int(r.day), r.day_of_week, int(r.is_weekend), int(r.is_month_end),
                    )
                    for r in dim_date.itertuples()
                ],
            )
            cur.executemany(
                """INSERT INTO FACT_BUDGET
                   (year, month, month_key, category_id, allocated_budget, warning_threshold_pct, currency)
                   VALUES (:1, :2, :3, :4, :5, :6, :7)""",
                [
                    (
                        int(r.year), int(r.month), r.month_key, int(r.category_id),
                        float(r.allocated_budget), float(r.warning_threshold_pct), r.currency,
                    )
                    for r in fact_bud.itertuples()
                ],
            )
            cur.executemany(
                """INSERT INTO FACT_EXPENSES
                   (transaction_id, date_key, category_id, payment_mode_id, transaction_time,
                    merchant, description, transaction_type, is_refund, is_uncategorised,
                    category_source, abs_amount, signed_amount, spend_bucket,
                    month_end_flag, late_month_end_flag, currency, notes)
                   VALUES (:1, :2, :3, :4, :5, :6, :7, :8, :9, :10, :11, :12, :13, :14, :15, :16, :17, :18)""",
                [
                    (
                        r.transaction_id, int(r.date_key), int(r.category_id), int(r.payment_mode_id),
                        r.transaction_time, r.merchant, r.description or None, r.transaction_type,
                        int(r.is_refund), int(r.is_uncategorised), r.category_source,
                        float(r.abs_amount), float(r.signed_amount), r.spend_bucket,
                        int(r.month_end_flag), int(r.late_month_end_flag), r.currency, r.notes or None,
                    )
                    for r in fact_exp.itertuples()
                ],
            )
            conn.commit()
            print("Successfully loaded all Star Schema tables into Oracle!")

            # Verify counts
            for tbl in ["DIM_CATEGORY", "DIM_PAYMENT_MODE", "DIM_DATE", "FACT_BUDGET", "FACT_EXPENSES"]:
                cur.execute(f"SELECT COUNT(*) FROM {tbl}")
                print(f"  {tbl:<18}: {cur.fetchone()[0]} rows")


def main():
    parser = argparse.ArgumentParser(description="Load cleaned data into Oracle Star Schema")
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=1521)
    parser.add_argument("--service", default="XEPDB1")
    parser.add_argument("--user", default="SYSTEM")
    parser.add_argument("--password", default="")
    parser.add_argument("--export-sql-only", action="store_true", help="Generate sql/02_load_inserts.sql without DB connection")
    args = parser.parse_args()

    if args.export_sql_only:
        export_sql_inserts()
    else:
        if not args.password:
            raise SystemExit("Error: Provide --password when connecting to Oracle, or use --export-sql-only.")
        load_via_oracledb(args.host, args.port, args.service, args.user, args.password)


if __name__ == "__main__":
    main()
