# Command-Line Expense Tracker

A small Python program that records daily expenses, saves them to a CSV file and prints a monthly summary. It uses only the Python standard library, so there is nothing to install.

## Features

- Add an expense with date, category, amount and note
- Rejects empty, non-numeric, zero or negative amounts with a clear message
- Saves every expense to `expenses.csv`, so data survives restarts
- Monthly summary: total spent, total per category and the largest expense
- Optional: monthly budget per category with over-budget warnings

## Requirements

Python 3.8 or newer.

## Usage

```bash
python3 expense_tracker.py add AMOUNT CATEGORY [NOTE] [--date YYYY-MM-DD]
python3 expense_tracker.py list
python3 expense_tracker.py summary [YYYY-MM]
python3 expense_tracker.py budget CATEGORY LIMIT
```

If `--date` is left out, today's date is used. If the month is left out of `summary`, the current month is used.

### Example commands and output

Add expenses:

```
$ python3 expense_tracker.py add 450 food "Lunch with friends" --date 2026-12-02
Added: 2026-12-02 | food | 450.00 | Lunch with friends

$ python3 expense_tracker.py add 2500 education "Python course" --date 2026-12-12
Added: 2026-12-12 | education | 2500.00 | Python course
```

Invalid input is rejected:

```
$ python3 expense_tracker.py add -50 food "bad"
Error: Amount must be greater than zero (no negative or zero expenses).

$ python3 expense_tracker.py add "" food "bad"
Error: Amount cannot be empty.

$ python3 expense_tracker.py add abc food "bad"
Error: Amount 'abc' is not a number.
```

Set a budget (optional upgrade) and get warned:

```
$ python3 expense_tracker.py budget food 800
Monthly budget for 'food' set to 800.00

$ python3 expense_tracker.py add 100 food "Tea" --date 2026-12-16
Added: 2026-12-16 | food | 100.00 | Tea
WARNING: 'food' is over budget: spent 1050.00 of 800.00 (over by 250.00)
```

Monthly summary:

```
$ python3 expense_tracker.py summary 2026-12
Summary for 2026-12
------------------------------
Total spent: 5649.00

Spent per category:
  education       2500.00
  transport       1200.00
  food            1050.00
  shopping         899.00

Largest expense: 2500.00 on 2026-12-12 (education: Python course)

WARNING: 'food' is over budget: spent 1050.00 of 800.00 (over by 250.00)
```

## Files

| File | Purpose |
|------|---------|
| `expense_tracker.py` | The program |
| `expenses.csv` | Sample data (columns: date, category, amount, note) |
| `budgets.json` | Sample budgets |

Use `--file` and `--budget-file` to point at different data files.

## How it works

- `parse_amount`, `parse_date` and `parse_category` check input and raise `ValueError` with a readable message.
- `save_expense` appends one row to the CSV; `load_expenses` reads them back.
- `totals_by_category` builds a dictionary of category totals for the summary.
