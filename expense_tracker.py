#!/usr/bin/env python3
"""Command-line expense tracker.

Records expenses to a CSV file and prints monthly summaries.
Uses only the Python standard library.
"""

import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

DATA_FILE = Path("expenses.csv")
BUDGET_FILE = Path("budgets.json")
FIELDS = ["date", "category", "amount", "note"]


# ---------- input checks ----------

def parse_date(text):
    """Return a date string in YYYY-MM-DD format or raise ValueError."""
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        raise ValueError(f"Invalid date '{text}'. Use the format YYYY-MM-DD, e.g. 2026-12-19.")


def parse_month(text):
    """Return a month string in YYYY-MM format or raise ValueError."""
    try:
        return datetime.strptime(text.strip(), "%Y-%m").strftime("%Y-%m")
    except ValueError:
        raise ValueError(f"Invalid month '{text}'. Use the format YYYY-MM, e.g. 2026-12.")


def parse_amount(text):
    """Return a positive float or raise ValueError with a clear message."""
    if text is None or str(text).strip() == "":
        raise ValueError("Amount cannot be empty.")
    try:
        amount = float(text)
    except ValueError:
        raise ValueError(f"Amount '{text}' is not a number.")
    if amount != amount or amount in (float("inf"), float("-inf")):
        raise ValueError("Amount must be a real number.")
    if amount <= 0:
        raise ValueError("Amount must be greater than zero (no negative or zero expenses).")
    return round(amount, 2)


def parse_category(text):
    category = (text or "").strip().lower()
    if not category:
        raise ValueError("Category cannot be empty.")
    return category


# ---------- file storage ----------

def load_expenses(path=DATA_FILE):
    """Read all expenses from the CSV file. Returns [] if the file does not exist."""
    if not path.exists():
        return []
    expenses = []
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            row["amount"] = float(row["amount"])
            expenses.append(row)
    return expenses


def save_expense(expense, path=DATA_FILE):
    """Append one expense to the CSV file, writing a header if the file is new."""
    is_new = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow(expense)


def load_budgets(path=BUDGET_FILE):
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def save_budgets(budgets, path=BUDGET_FILE):
    with path.open("w", encoding="utf-8") as f:
        json.dump(budgets, f, indent=2)


# ---------- summary logic ----------

def expenses_in_month(expenses, month):
    return [e for e in expenses if e["date"].startswith(month)]


def totals_by_category(expenses):
    totals = {}
    for e in expenses:
        totals[e["category"]] = totals.get(e["category"], 0) + e["amount"]
    return totals


def budget_warnings(expenses, budgets):
    """Return a list of warning strings for categories over budget."""
    warnings = []
    for category, spent in totals_by_category(expenses).items():
        limit = budgets.get(category)
        if limit is not None and spent > limit:
            warnings.append(
                f"WARNING: '{category}' is over budget: spent {spent:.2f} of {limit:.2f} "
                f"(over by {spent - limit:.2f})"
            )
    return warnings


# ---------- commands ----------

def cmd_add(args):
    try:
        date = parse_date(args.date) if args.date else datetime.now().strftime("%Y-%m-%d")
        category = parse_category(args.category)
        amount = parse_amount(args.amount)
    except ValueError as err:
        print(f"Error: {err}")
        return 1

    expense = {"date": date, "category": category, "amount": f"{amount:.2f}", "note": (args.note or "").strip()}
    save_expense(expense, args.file)
    print(f"Added: {date} | {category} | {amount:.2f} | {expense['note']}")

    # Optional upgrade: warn if this month's spending in the category is over budget
    month_items = expenses_in_month(load_expenses(args.file), date[:7])
    for w in budget_warnings(month_items, load_budgets(args.budget_file)):
        if f"'{category}'" in w:
            print(w)
    return 0


def cmd_list(args):
    expenses = load_expenses(args.file)
    if not expenses:
        print("No expenses recorded yet.")
        return 0
    for e in sorted(expenses, key=lambda x: x["date"]):
        print(f"{e['date']}  {e['category']:<12} {e['amount']:>10.2f}  {e['note']}")
    return 0


def cmd_summary(args):
    try:
        month = parse_month(args.month) if args.month else datetime.now().strftime("%Y-%m")
    except ValueError as err:
        print(f"Error: {err}")
        return 1

    items = expenses_in_month(load_expenses(args.file), month)
    if not items:
        print(f"No expenses found for {month}.")
        return 0

    total = sum(e["amount"] for e in items)
    by_category = totals_by_category(items)
    largest = max(items, key=lambda e: e["amount"])

    print(f"Summary for {month}")
    print("-" * 30)
    print(f"Total spent: {total:.2f}")
    print("\nSpent per category:")
    for category, amount in sorted(by_category.items(), key=lambda kv: kv[1], reverse=True):
        print(f"  {category:<12} {amount:>10.2f}")
    print(f"\nLargest expense: {largest['amount']:.2f} on {largest['date']} "
          f"({largest['category']}: {largest['note'] or 'no note'})")

    warnings = budget_warnings(items, load_budgets(args.budget_file))
    if warnings:
        print()
        for w in warnings:
            print(w)
    return 0


def cmd_budget(args):
    try:
        category = parse_category(args.category)
        limit = parse_amount(args.limit)
    except ValueError as err:
        print(f"Error: {err}")
        return 1
    budgets = load_budgets(args.budget_file)
    budgets[category] = limit
    save_budgets(budgets, args.budget_file)
    print(f"Monthly budget for '{category}' set to {limit:.2f}")
    return 0


# ---------- main ----------

def build_parser():
    parser = argparse.ArgumentParser(description="Simple command-line expense tracker")
    parser.add_argument("--file", type=Path, default=DATA_FILE, help="CSV file for expenses")
    parser.add_argument("--budget-file", type=Path, default=BUDGET_FILE, help="JSON file for budgets")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="add an expense")
    add.add_argument("amount", help="amount spent, e.g. 250.50")
    add.add_argument("category", help="category, e.g. food")
    add.add_argument("note", nargs="?", default="", help="optional note")
    add.add_argument("--date", help="date as YYYY-MM-DD (default: today)")
    add.set_defaults(func=cmd_add)

    ls = sub.add_parser("list", help="list all expenses")
    ls.set_defaults(func=cmd_list)

    summ = sub.add_parser("summary", help="monthly summary")
    summ.add_argument("month", nargs="?", help="month as YYYY-MM (default: this month)")
    summ.set_defaults(func=cmd_summary)

    bud = sub.add_parser("budget", help="set a monthly budget for a category")
    bud.add_argument("category")
    bud.add_argument("limit", help="monthly limit, e.g. 3000")
    bud.set_defaults(func=cmd_budget)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
