# Problem 2 - Illiquid Asset Valuation & Uncertainty Calibration

- **Candidate Name:** Nishita Kawadkar
- **Institution & Roll Identifier:** Vellore Institute of Technology | 23BCE11227
- **GitHub Repository:** https://github.com/Nishita-Kawadkar/yubi-challenge-nishita
- **Target Commit Hash:** a18d3026b7ad7e57e75cf32a283628434f58fcc6

## 1. Problem Definition

Many bonds trade rarely, so there is often no recent price. A useful engine gives an estimate, an honest range around it, and says when it should not quote.

## 2. Solution Approach and Use Case

Use case: a dealer needs a price for a bond with no recent trade.

1. Provide bonds, past trades and a government rate series (CSV).
2. The engine turns trade prices into spreads over the government curve.
3. A baseline averages recent spreads of the same and similar bonds.
4. An ML model predicts the baseline's error.
5. Conformal prediction sets a 90% range.
6. Each bond is marked OK, LOW_CONFIDENCE (range over 4 per 100) or REFUSED (no evidence, or over 10).

Trade-offs: correcting a baseline is easier to inspect than predicting price directly. Wide or refused quotes are preferred to narrow, wrong ones.

## 3. User Interface

A command line tool writes `quotes.csv`. A static HTML report shows each bond's estimate, range and status.

## 4. Architecture and Technical Approach

**Formulation:** yield = government yield(maturity) + spread. Price is the discounted semi-annual cash flows minus accrued interest. Yield is recovered by bisection.

**Baseline:** weights favour the same bond, same sector, close maturity and recent trades (10-day half-life, 45-day window).

**Model:** scikit-learn histogram gradient boosting with absolute-error loss, suited to small tabular data with outliers. A second model predicts the size of the error (scale).

**Range:** score = |error| / scale. The finite-sample conformal quantile of calibration scores, computed separately for fresh and stale (over 7 days) bonds, multiplies the scale.

**Adaptive step:** if the last 5 days of test-period trades miss more than expected, ranges widen.

**Time split:** train, calibrate and test are consecutive periods (days 15-69, 70-89, 90-119 on sample data).

**Data structures:** a time-ordered trade list and per-bond histories; NumPy arrays for batch prediction.

## 5. Invariants and Edge Conditions

Tested invariants:

- low <= estimate <= high
- no look-ahead: removing later trades does not change a quote
- the hidden true price is never a model input
- no quote wider than 10
- no quote without evidence
- price and yield round-trip; same seed gives same market

Edge and adversarial cases: spread shock, thin market, wrong trade prices, invalid CSV rows, unknown ratings, too little data, different history length.

Execution is a single process; the model is not designed for concurrent calls from several threads.

## 6. Benchmarks

Synthetic data: 300 bonds, 120 days, seed 42, 2,026 trades. Errors are per 100 face value, against the hidden true price.

| Metric                              | Result        |
| ----------------------------------- | ------------- |
| Baseline / model mean error         | 0.712 / 0.426 |
| Coverage fresh / stale (target 90%) | 98.3% / 93.4% |
| Six markets: error reduction        | 23-41%        |
| Six markets: stale coverage         | 90.4-97.4%    |

Calibration (seed 42, adaptive): targets 50, 80, 90, 95% achieved 65, 87, 95, 96%, so ranges are wider than needed.

Stress (coverage of answered quotes, fixed to adaptive): shock 53.2% to 87.8% (74.1% answered); thin market 94.3% to 95.5%; 2% wrong prices 88.2% to 92.6%.

Environment: Python 3.13.18, x86_64, 2 CPUs. Train and calibrate 1.04 s; single quote p50 1.93 ms, p99 2.31 ms; batch about 5,600 quotes/s. Timings vary by machine.

## 7. Trade-offs and Scaling Limits

- Simplicity over speed: each baseline estimate scans all trades. At 10x data, building training features grows roughly quadratically (not measured). Fix: index trades by rating and day, and cache features.
- Retraining is full, not incremental.
- Adaptive widening reacts only after new trades arrive.
- Limits and weights are hand-picked.
- Adaptive widening was added after seeing weak test results, so those test days are not fully unseen.
- Not validated on real market data; day-count conventions and curve shape are simplified.

## 8. AI Assistance Audit Log

**Tool:** Claude (Anthropic). It recommended which problem statements to choose from and generated the benchmarks.

**Flaw found:** The first version assumed the market would stay as it was during calibration. In a shock test, the 90% range held the true price only 53% of the time. We made ranges widen when recent trades miss, and it rose to 88%.

**Symptom:** stale coverage was 83.6% on one market, and a later shock test gave 53.2% overall.

**Diagnosis:** conformal ranges rely on new errors behaving like calibration errors. A market shift breaks this.

**Fix:** widen ranges using recent past misses (`widening()` in `model.py`), with a test. Shock coverage rose to 87.8%.
