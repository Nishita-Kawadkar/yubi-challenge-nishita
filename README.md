# Illiquid Bond Valuation with Calibrated Uncertainty

Yubi challenge, Problem 2. Estimates a price and a 90% range for bonds that rarely trade, and refuses when the range is too wide to be useful.

## One command (build, test, run on sample data)

    docker build -t bondval . && docker run --rm bondval

or `make run`. It runs the tests, evaluation, stress scenarios, latency report and a CSV quoting run.

## Execution flow

    market.py (synthetic) or data_io.py (CSV)
      -> baseline.py   trade price -> spread; weighted peer average
      -> model.py      ML correction, conformal range, adaptive widening, status
      -> evaluate.py / stress.py / latency.py / cli.py / demo.py

## Run on your own data

A folder with three files (rates as decimals):

| File | Columns |
|---|---|
| `bonds.csv` | bond_id, rating (AAA, AA, A, BBB), sector (PSU, Bank, NBFC, Infra), coupon, years (to maturity at day 0) |
| `trades.csv` | bond_id, day, price (clean, per 100) |
| `curve.csv` | day (0, 1, 2, ...), level (government short rate) |

Without Docker (Python 3.12+), after `pip install -r requirements.txt`:

    # macOS/Linux: export PYTHONPATH=src
    # Windows PowerShell: $env:PYTHONPATH="src"
    python -m bondval.cli export sample
    python -m bondval.cli quote sample      # writes sample/quotes.csv

Quotes are for the last day in `curve.csv`, using only earlier trades. Bad trade rows are rejected and counted.

Other commands: `pytest`, `python -m bondval`, `python -m bondval.stress`, `python -m bondval.benchmark`, `python -m bondval.latency`, `python -m bondval.demo` (writes `report.html`).

## Limits

All results use synthetic data. Day-count conventions are not modelled. The government curve shape is fixed: `level + 0.008 * (1 - exp(-years/4))`.
