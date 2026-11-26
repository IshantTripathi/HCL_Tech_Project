"""
render_diagram.py
-----------------
Renders a clean, publication-quality Star Schema ER diagram in both PNG and SVG
into /diagrams/star_schema.png and /diagrams/star_schema.svg using matplotlib,
complementing /diagrams/star_schema.mmd (Mermaid source).
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIAG_DIR = os.path.join(BASE_DIR, "diagrams")
os.makedirs(DIAG_DIR, exist_ok=True)


def draw_table(ax, x, y, w, title, fields, header_color="#1F4E78", body_color="#F7F9FC"):
    row_h = 0.28
    header_h = 0.40
    total_h = header_h + len(fields) * row_h + 0.12

    # Card shadow/body
    body = FancyBboxPatch(
        (x, y - total_h), w, total_h,
        boxstyle="round,pad=0.04,rounding_size=0.08",
        linewidth=1.4, edgecolor=header_color, facecolor=body_color, zorder=2
    )
    ax.add_patch(body)

    # Header box
    header = FancyBboxPatch(
        (x, y - header_h), w, header_h,
        boxstyle="round,pad=0.04,rounding_size=0.08",
        linewidth=1.4, edgecolor=header_color, facecolor=header_color, zorder=3
    )
    ax.add_patch(header)
    ax.text(x + w / 2, y - header_h / 2, title, color="white", fontsize=10.5,
            fontweight="bold", ha="center", va="center", zorder=4, family="monospace")

    for i, (fname, ftype, badge) in enumerate(fields):
        ry = y - header_h - 0.18 - i * row_h
        badge_str = f"[{badge}] " if badge else "     "
        color = "#B03A2E" if badge == "PK" else ("#1B4F72" if badge == "FK" else "#2C3E50")
        weight = "bold" if badge in ("PK", "FK") else "normal"
        ax.text(x + 0.12, ry, f"{badge_str}{fname}", fontsize=8.3, color=color,
                fontweight=weight, ha="left", va="center", zorder=4, family="monospace")
        ax.text(x + w - 0.12, ry, ftype, fontsize=8.0, color="#5D6D7E",
                ha="right", va="center", zorder=4, family="monospace")

    return (x, y - total_h / 2, x + w, y - total_h / 2, x + w / 2, y, x + w / 2, y - total_h)


def render_star_schema():
    fig, ax = plt.subplots(figsize=(15, 9.5))
    ax.set_xlim(0, 15)
    ax.set_ylim(0, 9.5)
    ax.axis("off")

    ax.text(7.5, 9.15, "Personal Expense Tracker — Oracle Star Schema",
            fontsize=15, fontweight="bold", ha="center", va="center", color="#17202A")
    ax.text(7.5, 8.80, "Fact Tables: FACT_EXPENSES & FACT_BUDGET  |  Dimension Tables: DIM_DATE, DIM_CATEGORY, DIM_PAYMENT_MODE",
            fontsize=9.5, ha="center", va="center", color="#566573")

    # Draw Tables
    # Center: FACT_EXPENSES
    draw_table(
        ax, 5.1, 8.2, 4.8, "FACT_EXPENSES",
        [
            ("transaction_id", "VARCHAR2(30)", "PK"),
            ("date_key", "NUMBER(8)", "FK"),
            ("category_id", "NUMBER(10)", "FK"),
            ("payment_mode_id", "NUMBER(10)", "FK"),
            ("transaction_time", "VARCHAR2(10)", ""),
            ("merchant", "VARCHAR2(120)", ""),
            ("transaction_type", "VARCHAR2(20)", ""),
            ("is_refund", "NUMBER(1)", ""),
            ("is_uncategorised", "NUMBER(1)", ""),
            ("abs_amount", "NUMBER(12,2)", ""),
            ("signed_amount", "NUMBER(12,2)", ""),
            ("spend_bucket", "VARCHAR2(30)", ""),
            ("month_end_flag", "NUMBER(1)", ""),
            ("late_month_end_flag", "NUMBER(1)", ""),
        ],
        header_color="#1B4F72",
    )

    # Left Top: DIM_DATE
    draw_table(
        ax, 0.4, 8.2, 3.6, "DIM_DATE",
        [
            ("date_key", "NUMBER(8)", "PK"),
            ("full_date", "DATE", ""),
            ("year / quarter / month", "NUMBER", ""),
            ("month_key", "VARCHAR2(7)", ""),
            ("month_name", "VARCHAR2(20)", ""),
            ("day / day_of_week", "NUMBER/STR", ""),
            ("is_weekend", "NUMBER(1)", ""),
            ("is_month_end", "NUMBER(1)", ""),
        ],
        header_color="#117A65",
    )

    # Left Bottom: DIM_PAYMENT_MODE
    draw_table(
        ax, 0.4, 3.6, 3.6, "DIM_PAYMENT_MODE",
        [
            ("payment_mode_id", "NUMBER(10)", "PK"),
            ("payment_mode_name", "VARCHAR2(50)", ""),
            ("channel_type", "VARCHAR2(50)", ""),
        ],
        header_color="#117A65",
    )

    # Right Top: DIM_CATEGORY
    draw_table(
        ax, 11.0, 8.2, 3.6, "DIM_CATEGORY",
        [
            ("category_id", "NUMBER(10)", "PK"),
            ("category_name", "VARCHAR2(100)", ""),
            ("category_group", "VARCHAR2(100)", ""),
        ],
        header_color="#117A65",
    )

    # Right Bottom: FACT_BUDGET
    draw_table(
        ax, 11.0, 4.9, 3.6, "FACT_BUDGET",
        [
            ("budget_id", "NUMBER", "PK"),
            ("category_id", "NUMBER(10)", "FK"),
            ("year / month", "NUMBER", ""),
            ("month_key", "VARCHAR2(7)", ""),
            ("allocated_budget", "NUMBER(12,2)", ""),
            ("warning_threshold_pct", "NUMBER(5,2)", ""),
            ("currency", "VARCHAR2(10)", ""),
        ],
        header_color="#7D3C98",
    )

    # Bottom Center: BUDGET_ALERT_LOG
    draw_table(
        ax, 5.1, 2.3, 4.8, "BUDGET_ALERT_LOG (PL/SQL Audit)",
        [
            ("alert_id", "NUMBER", "PK"),
            ("month_key / category_name", "VARCHAR2", ""),
            ("allocated_budget / actual", "NUMBER(12,2)", ""),
            ("utilisation_pct / status", "BREACH/WARN/OK", ""),
        ],
        header_color="#922B21",
    )

    # Relationship lines with cardinality labels
    arrow_kw = dict(arrowstyle="-|>", lw=1.8, color="#34495E")
    # DIM_DATE -> FACT_EXPENSES
    ax.annotate("", xy=(5.1, 7.35), xytext=(4.0, 7.35), arrowprops=arrow_kw, zorder=1)
    ax.text(4.55, 7.52, "1 : N\ndate_key", fontsize=8, ha="center", color="#2C3E50", fontweight="bold")

    # DIM_PAYMENT_MODE -> FACT_EXPENSES
    ax.annotate("", xy=(5.1, 6.80), xytext=(4.0, 2.95),
                arrowprops=dict(arrowstyle="-|>", lw=1.8, color="#34495E", connectionstyle="angle,angleA=0,angleB=90,rad=6"), zorder=1)
    ax.text(4.45, 4.60, "1 : N\npayment_mode_id", fontsize=8, ha="center", color="#2C3E50", fontweight="bold")

    # DIM_CATEGORY -> FACT_EXPENSES
    ax.annotate("", xy=(9.9, 7.10), xytext=(11.0, 7.45), arrowprops=arrow_kw, zorder=1)
    ax.text(10.45, 7.55, "1 : N\ncategory_id", fontsize=8, ha="center", color="#2C3E50", fontweight="bold")

    # DIM_CATEGORY -> FACT_BUDGET
    ax.annotate("", xy=(12.8, 4.95), xytext=(12.8, 6.80), arrowprops=arrow_kw, zorder=1)
    ax.text(13.55, 5.90, "1 : N\ncategory_id", fontsize=8, ha="center", color="#2C3E50", fontweight="bold")

    # PL/SQL dashed link
    ax.annotate("", xy=(7.5, 2.35), xytext=(7.5, 3.65),
                arrowprops=dict(arrowstyle="-|>", lw=1.5, ls="--", color="#922B21"), zorder=1)
    ax.text(8.55, 3.00, "sp_check_monthly_budgets\n(PL/SQL Audit)", fontsize=8, ha="center", color="#922B21", fontweight="bold")

    plt.tight_layout()
    png_path = os.path.join(DIAG_DIR, "star_schema.png")
    svg_path = os.path.join(DIAG_DIR, "star_schema.svg")
    plt.savefig(png_path, dpi=200, bbox_inches="tight")
    plt.savefig(svg_path, bbox_inches="tight")
    plt.close()
    print(f"Rendered Star Schema diagrams:\n  {png_path}\n  {svg_path}")


if __name__ == "__main__":
    render_star_schema()
