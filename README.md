<div align="center">

# Illiquid Bond Valuation

### A price, a 90% range, and the honesty to say _“I don’t know”_

[![ci](https://github.com/Nishita-Kawadkar/yubi-challenge-nishita/actions/workflows/ci.yml/badge.svg)](https://github.com/Nishita-Kawadkar/yubi-challenge-nishita/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.9.1-F7931E?logo=scikitlearn&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-one%20command-2496ED?logo=docker&logoColor=white)

**Yubi Challenge · Problem 2 · Illiquid Asset Valuation & Uncertainty Calibration**

</div>

---

## Run it in one command

```bash
docker build -t bondval . && docker run --rm bondval
```

Or `make run`. This builds, tests, evaluates, stress tests, times the model and prices a sample CSV dataset.

## The problem

Many bonds rarely trade, so there is often no recent price. A single guessed number hides how unsure we are. This engine returns:

|       Status        | Meaning                               |
| :-----------------: | ------------------------------------- |
|       🟢 `OK`       | Estimate with a usable 90% range      |
| 🟠 `LOW_CONFIDENCE` | Range wider than 4 per 100 face value |
|    🔴 `REFUSED`     | No evidence, or range wider than 10   |

## 📊 Results

> All results are on **synthetic data**, where the true price is known and used only for scoring.

|                                    | Baseline | **Model** |
| ---------------------------------- | :------: | :-------: |
| Mean price error per 100 (seed 42) |  0.712   | **0.426** |

**23–41% lower error** than the baseline across six simulated markets.

### When the market gets hit

| Scenario                    | Fixed ranges | Adaptive ranges |
| --------------------------- | :----------: | :-------------: |
| Sudden spread shock         |    53.2%     |    **87.8%**    |
| Thin market (40% of trades) |    94.3%     |    **95.5%**    |
| 2% wrong trade prices       |    88.2%     |    **92.6%**    |

<sub>Share of true prices inside the 90% range, counting answered quotes only. In the shock case the adaptive model answers 74.1% of quotes.</sub>

## Demo: during a market shock

![Demo report showing estimates, ranges and status labels](docs/demo.png)

## How it works

```mermaid
flowchart LR
    A[(Bonds, trades,<br/>rate curve)] --> B[Price to spread]
    B --> C[Baseline<br/>similar bonds]
    C --> D[ML error<br/>correction]
    D --> E[Conformal<br/>90% range]
    E --> F[Adaptive<br/>widening]
    F --> G{Range width}
    G -->|up to 4| H[OK]
    G -->|4 to 10| I[LOW_CONFIDENCE]
    G -->|over 10| J[REFUSED]
```

A bond with no evidence at all is refused at the baseline step.

## Guarantees checked by tests

- Low ≤ estimate ≤ high
- No look-ahead: later trades never change a quote
- The hidden true price is never a model input
- No quote without evidence, or wider than 10
- Bad CSV trade rows are rejected and counted

## Bring your own data

| File         | Columns (rates as decimals)                                                                                        |
| ------------ | ------------------------------------------------------------------------------------------------------------------ |
| `bonds.csv`  | `bond_id`, `rating` (AAA, AA, A, BBB), `sector` (PSU, Bank, NBFC, Infra), `coupon`, `years` (to maturity at day 0) |
| `trades.csv` | `bond_id`, `day`, `price` (clean, per 100)                                                                         |
| `curve.csv`  | `day` (0, 1, 2, …), `level` (government short rate)                                                                |

Quotes are for the last day in `curve.csv`, using only earlier trades.

<details>
<summary><b> Run without Docker (Python 3.12+)</b></summary>

```bash
pip install -r requirements.txt

export PYTHONPATH=src          # macOS / Linux
$env:PYTHONPATH="src"          # Windows PowerShell

python -m bondval.cli export sample
python -m bondval.cli quote sample     # writes sample/quotes.csv
```

| Command                       | What it does          |
| ----------------------------- | --------------------- |
| `pytest`                      | Run all tests         |
| `python -m bondval`           | Main evaluation       |
| `python -m bondval.stress`    | Stress scenarios      |
| `python -m bondval.benchmark` | Six-market comparison |
| `python -m bondval.latency`   | Speed report          |
| `python -m bondval.demo`      | Writes `report.html`  |

</details>

## Project layout

```text
src/bondval/
├── pricing.py     bond maths
├── market.py      synthetic market
├── data_io.py     CSV load and validation
├── baseline.py    peer-spread estimate
├── model.py       ML, ranges, status
├── evaluate.py    scoring
└── cli · stress · benchmark · latency · demo
tests/             automated tests
```

## Honest limits

- Not validated on real market data.
- Day-count conventions are not modelled.
- Government curve shape is fixed: `level + 0.008 * (1 - exp(-years/4))`.
- Widening reacts only after new trades arrive.

Full write-up: [SUBMISSION.md](SUBMISSION.md)

---

<div align="center">

Built by **Nishita Kawadkar** (see the [audit log](SUBMISSION.md))

</div>
