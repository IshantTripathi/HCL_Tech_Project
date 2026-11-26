"""
generate_data.py
----------------
Generates a realistic 6-month (Jan 2026 - Jun 2026) personal expense dataset
and monthly budget target file in /data/raw/.

Deliberately embeds key test cases and data-quality challenges:
1. Uncategorised expenses (some recoverable via keyword rules, some genuinely ambiguous)
2. Refund entries (negative amounts and/or 'Refund' transaction_type)
3. Month-end boundary dates (last day of month at 23:45 - 23:59 with mixed formats)
4. Duplicate records, extra whitespace, inconsistent casing, and a few invalid rows
"""

import os
import random
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

SEED = 42
random.seed(SEED)
np.random.seed(SEED)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)

# Category -> [(merchant, description_template, min_amt, max_amt), ...]
CATEGORY_CATALOG = {
    "Rent & Housing": [
        ("Sunrise Apartments", "Monthly House Rent", 15000, 15000),
        ("RWA Maintenance", "Society Maintenance Fee", 1800, 1800),
        ("Urban Company", "Plumbing & Electrical Repair", 450, 1600),
    ],
    "Groceries": [
        ("Blinkit", "Blinkit Instant Grocery Order", 180, 950),
        ("BigBasket", "BigBasket Weekly Staples", 650, 2400),
        ("DMart", "DMart Supermarket Bill", 900, 3200),
        ("Mother Dairy", "Milk Bread & Dairy", 80, 320),
    ],
    "Food & Dining": [
        ("Swiggy", "Swiggy Food Delivery", 180, 750),
        ("Zomato", "Zomato Dinner Order", 210, 890),
        ("Cafe Coffee Day", "Coffee & Snacks", 160, 480),
        ("Dominos", "Dominos Pizza Order", 350, 920),
        ("Haldirams", "Lunch & Sweets", 220, 680),
    ],
    "Transport & Fuel": [
        ("Uber", "Uber Cab Ride", 110, 520),
        ("Ola", "Ola Auto / Mini Ride", 85, 420),
        ("Delhi Metro", "Metro Smart Card Recharge", 200, 600),
        ("IndianOil", "Petrol Refill", 500, 2200),
        ("IRCTC", "Train Ticket Booking", 450, 1950),
    ],
    "Utilities & Bills": [
        ("BSES Power", "Monthly Electricity Bill", 1100, 2900),
        ("Airtel Fiber", "Broadband Wi-Fi Plan", 943, 943),
        ("Jio Postpaid", "Mobile Recharge Bill", 470, 599),
        ("Indane Gas", "LPG Cylinder Booking", 903, 903),
    ],
    "Shopping & Apparel": [
        ("Amazon India", "Amazon Online Shopping", 399, 4500),
        ("Flipkart", "Flipkart Electronics & Home", 499, 5200),
        ("Myntra", "Myntra Apparel Purchase", 699, 3400),
        ("Decathlon", "Sports Gear & Shoes", 899, 2999),
    ],
    "Healthcare & Pharmacy": [
        ("Apollo Pharmacy", "Medicines & Supplements", 150, 1250),
        ("Tata 1mg", "1mg Pharmacy Order", 220, 1400),
        ("Dr Lal PathLabs", "Diagnostic Blood Test", 650, 2100),
    ],
    "Entertainment & Subscriptions": [
        ("Netflix", "Netflix Monthly Plan", 649, 649),
        ("Spotify", "Spotify Premium Student", 59, 119),
        ("BookMyShow", "Movie Tickets Weekend", 380, 1150),
        ("PVR Cinemas", "Cinema Snacks & Tickets", 450, 1300),
    ],
    "Education & Books": [
        ("Coursera", "Data Analytics Course Fee", 1200, 2800),
        ("Udemy", "SQL & Power BI Course", 449, 799),
        ("Crossword", "Technical Books & Notes", 350, 1100),
    ],
}

PAYMENT_MODES = ["UPI", "Credit Card", "Debit Card", "Net Banking", "Cash"]
MODE_WEIGHTS = [0.50, 0.22, 0.16, 0.07, 0.05]

# Monthly Budgets per category (INR)
MONTHLY_BUDGETS = {
    "Rent & Housing": 17500,
    "Groceries": 15000,
    "Food & Dining": 9500,
    "Transport & Fuel": 8500,
    "Utilities & Bills": 4000,
    "Shopping & Apparel": 18000,
    "Healthcare & Pharmacy": 4500,
    "Entertainment & Subscriptions": 2800,
    "Education & Books": 2500,
    "Misc/Uncategorised": 1500,
}


def random_time_normal():
    hour = random.randint(8, 22)
    minute = random.randint(0, 59)
    sec = random.randint(0, 59)
    return f"{hour:02d}:{minute:02d}:{sec:02d}"


def messy_case(val: str) -> str:
    r = random.random()
    if r < 0.12:
        return f"  {val.lower()} "
    elif r < 0.22:
        return f"{val.upper()}  "
    return val


def generate_dataset():
    rows = []
    txn_counter = 1001

    months = [
        (2026, 1, 31),
        (2026, 2, 28),
        (2026, 3, 31),
        (2026, 4, 30),
        (2026, 5, 31),
        (2026, 6, 30),
    ]

    for year, month, last_day in months:
        # Fixed monthly bills (Rent, Maintenance, Fiber, Netflix, Spotify)
        fixed_txns = [
            ("Rent & Housing", "Sunrise Apartments", "Monthly House Rent", 15000, "Net Banking", 3),
            ("Rent & Housing", "RWA Maintenance", "Society Maintenance Fee", 1800, "UPI", 5),
            ("Utilities & Bills", "Airtel Fiber", "Broadband Wi-Fi Plan", 943, "UPI", 7),
            ("Utilities & Bills", "BSES Power", "Monthly Electricity Bill", round(random.uniform(1350, 2850), 2), "Net Banking", 10),
            ("Utilities & Bills", "Jio Postpaid", "Mobile Recharge Bill", 499, "UPI", 12),
            ("Entertainment & Subscriptions", "Netflix", "Netflix Monthly Plan", 649, "Credit Card", 14),
            ("Entertainment & Subscriptions", "Spotify", "Spotify Premium Student", 119, "UPI", 15),
        ]
        for cat, merch, desc, amt, mode, day in fixed_txns:
            rows.append({
                "transaction_id": f"TXN-{txn_counter}",
                "transaction_date": f"{year}-{month:02d}-{day:02d}",
                "transaction_time": random_time_normal(),
                "merchant": merch,
                "description": desc,
                "category": messy_case(cat),
                "payment_mode": messy_case(mode),
                "amount": float(amt),
                "transaction_type": "Expense",
                "currency": "INR",
                "notes": "Recurring monthly payment",
            })
            txn_counter += 1

        # Variable daily transactions (~65 per month, intentionally higher in Mar & May for breach testing)
        n_var = 68 if month in (3, 5) else 58
        var_categories = [
            "Groceries", "Food & Dining", "Transport & Fuel",
            "Shopping & Apparel", "Healthcare & Pharmacy",
            "Entertainment & Subscriptions", "Education & Books"
        ]
        cat_weights = [0.22, 0.30, 0.18, 0.14, 0.06, 0.06, 0.04]
        if month in (3, 5):
            cat_weights = [0.20, 0.34, 0.15, 0.18, 0.05, 0.05, 0.03]

        for _ in range(n_var):
            cat = random.choices(var_categories, weights=cat_weights, k=1)[0]
            merch, desc, min_a, max_a = random.choice(CATEGORY_CATALOG[cat])
            day = random.randint(1, last_day - 1)
            amt = round(random.uniform(min_a, max_a), 2)
            mode = random.choices(PAYMENT_MODES, weights=MODE_WEIGHTS, k=1)[0]
            rows.append({
                "transaction_id": f"TXN-{txn_counter}",
                "transaction_date": f"{year}-{month:02d}-{day:02d}",
                "transaction_time": random_time_normal(),
                "merchant": messy_case(merch),
                "description": desc,
                "category": messy_case(cat),
                "payment_mode": messy_case(mode),
                "amount": amt,
                "transaction_type": "Expense",
                "currency": "INR",
                "notes": "",
            })
            txn_counter += 1

        # --- KEY TEST CASE A: Uncategorised Expenses ---
        # 4 recoverable via keyword rules + 2 genuinely ambiguous per month (36 total)
        recoverable_samples = [
            ("Swiggy", "Swiggy late night snack order", 290, "UPI"),
            ("Uber", "Uber ride from college", 245, "UPI"),
            ("Blinkit", "Blinkit grocery essentials", 410, "Debit Card"),
            ("Apollo Pharmacy", "Apollo pharmacy pain relief", 320, "UPI"),
        ]
        for idx, (merch, desc, amt, mode) in enumerate(recoverable_samples):
            blank_label = random.choice(["", "Uncategorised", "uncategorized", "N/A"])
            rows.append({
                "transaction_id": f"TXN-{txn_counter}",
                "transaction_date": f"{year}-{month:02d}-{random.randint(4, 24):02d}",
                "transaction_time": random_time_normal(),
                "merchant": merch,
                "description": desc,
                "category": blank_label,
                "payment_mode": mode,
                "amount": round(amt + random.uniform(10, 120), 2),
                "transaction_type": "Expense",
                "currency": "INR",
                "notes": "Missing category in raw export",
            })
            txn_counter += 1

        ambiguous_samples = [
            ("Local Vendor", "UPI Transfer - Misc Vendor", 350, "UPI"),
            ("Cash Withdrawal / Misc", "Unknown POS Petty Expense", 500, "Cash"),
        ]
        for merch, desc, amt, mode in ambiguous_samples:
            rows.append({
                "transaction_id": f"TXN-{txn_counter}",
                "transaction_date": f"{year}-{month:02d}-{random.randint(6, 26):02d}",
                "transaction_time": random_time_normal(),
                "merchant": merch,
                "description": desc,
                "category": random.choice(["", "Uncategorised"]),
                "payment_mode": mode,
                "amount": round(amt + random.uniform(25, 250), 2),
                "transaction_type": "Expense",
                "currency": "INR",
                "notes": "No merchant category tag",
            })
            txn_counter += 1

        # --- KEY TEST CASE B: Refund Entries ---
        # 3 refunds per month (18 total): mix of negative amounts and positive amounts marked Refund
        refund_samples = [
            ("Amazon India", "Amazon Order Return Refund", "Shopping & Apparel", "Credit Card", -1299.00),
            ("Swiggy", "Swiggy Cancelled Order Refund", "Food & Dining", "UPI", -340.50),
            ("IRCTC", "IRCTC Cancelled Ticket Refund", "Transport & Fuel", "Net Banking", 620.00),  # positive sign quirk!
        ]
        for merch, desc, cat, mode, amt in refund_samples:
            adj_amt = round(amt * random.uniform(0.85, 1.15), 2)
            rows.append({
                "transaction_id": f"TXN-{txn_counter}",
                "transaction_date": f"{year}-{month:02d}-{random.randint(8, 27):02d}",
                "transaction_time": random_time_normal(),
                "merchant": merch,
                "description": desc,
                "category": cat,
                "payment_mode": mode,
                "amount": adj_amt,
                "transaction_type": "Refund",
                "currency": "INR",
                "notes": "Refund reversal entry",
            })
            txn_counter += 1

        # --- KEY TEST CASE C: Month-End Boundary Dates ---
        # 2-3 late-night transactions on the exact last day of each month (23:45 - 23:59)
        boundary_samples = [
            ("Zomato", "Late night dinner order on month-end", "Food & Dining", "UPI", 465.00, f"{year}-{month:02d}-{last_day:02d}", "23:52:18"),
            ("Amazon India", "Month-end flash sale order", "Shopping & Apparel", "Credit Card", 1499.00, f"{last_day:02d}-{month:02d}-{year}", "23:58:41"),
        ]
        if month in (3, 6):
            boundary_samples.append(
                ("Uber", "Quarter-end late night cab", "Transport & Fuel", "UPI", 310.00, f"{year}/{month:02d}/{last_day:02d}", "23:59:10")
            )
        for merch, desc, cat, mode, amt, dt_str, tm_str in boundary_samples:
            rows.append({
                "transaction_id": f"TXN-{txn_counter}",
                "transaction_date": dt_str,
                "transaction_time": tm_str,
                "merchant": merch,
                "description": desc,
                "category": cat,
                "payment_mode": mode,
                "amount": round(amt + random.uniform(0, 150), 2),
                "transaction_type": "Expense",
                "currency": "INR",
                "notes": "Month-end boundary timestamp",
            })
            txn_counter += 1

    df = pd.DataFrame(rows)

    # --- KEY TEST CASE D: Duplicates & Invalid Rows ---
    # Inject 6 exact duplicate rows
    dup_indices = [10, 45, 112, 180, 265, 340]
    dups = df.iloc[dup_indices].copy()
    df = pd.concat([df, dups], ignore_index=True)

    # Inject 3 invalid/corrupted rows (missing amount, negative non-refund zero/NaN, bad date)
    invalid_rows = pd.DataFrame([
        {
            "transaction_id": "TXN-9901",
            "transaction_date": "2026-02-14",
            "transaction_time": "14:22:00",
            "merchant": "Unknown App",
            "description": "Failed gateway sync - null amount",
            "category": "Shopping & Apparel",
            "payment_mode": "UPI",
            "amount": np.nan,
            "transaction_type": "Expense",
            "currency": "INR",
            "notes": "Corrupted export row",
        },
        {
            "transaction_id": "TXN-9902",
            "transaction_date": "INVALID_DATE",
            "transaction_time": "10:05:00",
            "merchant": "DMart",
            "description": "Corrupted date string",
            "category": "Groceries",
            "payment_mode": "Debit Card",
            "amount": 540.00,
            "transaction_type": "Expense",
            "currency": "INR",
            "notes": "Corrupted export row",
        },
        {
            "transaction_id": "TXN-9903",
            "transaction_date": "2026-04-19",
            "transaction_time": "16:40:00",
            "merchant": "Test Merchant",
            "description": "Zero amount auth ping",
            "category": "Utilities & Bills",
            "payment_mode": "Credit Card",
            "amount": 0.0,
            "transaction_type": "Expense",
            "currency": "INR",
            "notes": "Card verification ping",
        },
    ])
    df = pd.concat([df, invalid_rows], ignore_index=True)

    # Shuffle deterministically while preserving realism
    df = df.sample(frac=1.0, random_state=SEED).reset_index(drop=True)

    expenses_path = os.path.join(RAW_DIR, "expenses.csv")
    df.to_csv(expenses_path, index=False)

    # Generate monthly_budgets.csv
    budget_rows = []
    for year, month, _ in months:
        month_key = f"{year}-{month:02d}"
        for cat, limit in MONTHLY_BUDGETS.items():
            budget_rows.append({
                "year": year,
                "month": month,
                "month_key": month_key,
                "category": cat,
                "allocated_budget": float(limit),
                "warning_threshold_pct": 85.0,
                "currency": "INR",
            })

    budget_df = pd.DataFrame(budget_rows)
    budgets_path = os.path.join(RAW_DIR, "monthly_budgets.csv")
    budget_df.to_csv(budgets_path, index=False)

    print(f"Generated raw expenses: {expenses_path} ({len(df)} rows)")
    print(f"Generated raw budgets : {budgets_path} ({len(budget_df)} rows)")


if __name__ == "__main__":
    generate_dataset()
