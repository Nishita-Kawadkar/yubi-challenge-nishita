# Illiquid Bond Valuation with Calibrated Uncertainty

Yubi challenge, Problem 2. Work in progress.

## Run
    docker build -t bondval . && docker run --rm bondval

Benchmark on six markets: `docker run --rm bondval python -m bondval.benchmark`

Without Docker (Python 3.12 or newer):

    pip install -r requirements.txt
    pytest
    PYTHONPATH=src python -m bondval          # macOS/Linux
    $env:PYTHONPATH="src"; python -m bondval  # Windows PowerShell

## Status
- [x] Synthetic market with hidden true prices, price-from-yield
- [x] Baseline estimator (recent peer spreads)
- [x] ML model and calibrated price ranges
- [x] Stress tests, benchmarks, demo

Stress scenarios: `python -m bondval.stress`. Demo page: `python -m bondval.demo`, then open `report.html`.

All data is synthetic. Day-count conventions are not modelled.
