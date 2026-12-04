"""ML correction on top of the baseline, with conformal price ranges.

Time split by share of the history (days shown for the 120-day sample):
train 1/8 to 7/12 [15, 70), calibrate to 3/4 [70, 90), test [90, end).
Only observed trades are used as labels; the hidden true price is never read.
"""
from dataclasses import dataclass

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

from .baseline import Baseline
from .market import RATINGS, SECTORS, Market, govt_yield
from .pricing import clean_price

STALE_DAYS = 7
RECENT_DAYS = 5          # look-back for detecting that conditions have changed
LOW_CONFIDENCE_WIDTH = 4.0
REFUSE_WIDTH = 10.0      # per 100 face value; wider than this is not a usable quote


def split_days(days: int):
    """(train start, calibration start, test start) as shares of the history length."""
    return days // 8, days * 7 // 12, days * 3 // 4


@dataclass(frozen=True)
class Quote:
    price: float
    low: float
    high: float
    stale: bool
    status: str  # "OK" or "LOW_CONFIDENCE"


def conformal_quantile(scores, coverage: float) -> float:
    """Finite-sample split-conformal quantile: the ceil((n+1)*coverage)-th smallest score."""
    n = len(scores)
    rank = int(np.ceil((n + 1) * coverage))
    if rank > n:
        return float("inf")  # too few examples to promise this coverage
    return float(np.sort(scores)[rank - 1])


class ValuationModel:
    def __init__(self, market: Market, coverage: float = 0.90, adaptive: bool = True):
        if not 0 < coverage < 1:
            raise ValueError("coverage must be between 0 and 1")
        train_start, calib_start, self.test_start = split_days(market.days)
        self.coverage, self.adaptive = coverage, adaptive
        self._widen = {}
        self.baseline = Baseline(market)
        self.own = {}  # bond_id -> [(day, spread)], oldest first
        for day, bond, spread in self.baseline.history:
            self.own.setdefault(bond.bond_id, []).append((day, spread))

        train = self._rows(train_start, calib_start)
        calib = self._rows(calib_start, self.test_start)
        if len(train) < 100 or len(calib) < 50:
            raise ValueError("not enough trades to train and calibrate")

        x = np.array([r[0] for r in train])
        y = np.array([r[1] for r in train])
        # Model 1: how far the baseline is off. Model 2: how large that miss usually is.
        # Model 2 learns from errors on later data than Model 1 saw, so they are not too small.
        cut = int(len(train) * 0.6)
        early = self._fit(x[:cut], y[:cut])
        miss = np.abs(y[cut:] - early.predict(x[cut:]))
        self.scale_model = self._fit(x[cut:], miss)
        self.mean_model = self._fit(x, y)

        cx = np.array([r[0] for r in calib])
        scores = np.abs(np.array([r[1] for r in calib]) - self.mean_model.predict(cx)) / self._scale(cx)
        stale = np.array([r[2] for r in calib])
        # Calibrate fresh and stale bonds separately so one group cannot hide the other.
        self.q = {}
        for group in (False, True):
            part = scores[stale == group]
            q = conformal_quantile(part, coverage)
            self.q[group] = q if np.isfinite(q) else conformal_quantile(scores, coverage)

    def widening(self, day: int) -> float:
        """>= 1. Grows when trades from the last few days miss by more than calibration did."""
        if not self.adaptive or day <= self.test_start:
            return 1.0
        if day not in self._widen:
            rows = self._rows(max(self.test_start, day - RECENT_DAYS), day)
            factor = 1.0
            if len(rows) >= 20:
                x = np.array([r[0] for r in rows])
                miss = np.abs(np.array([r[1] for r in rows]) - self.mean_model.predict(x))
                scores = miss / self._scale(x) / np.array([self.q[r[2]] for r in rows])
                factor = conformal_quantile(scores, self.coverage)
                factor = max(1.0, factor) if np.isfinite(factor) else 1.0
            self._widen[day] = factor
        return self._widen[day]

    @staticmethod
    def _fit(x, y):
        return HistGradientBoostingRegressor(
            loss="absolute_error", max_depth=3, learning_rate=0.05, max_iter=150,
            min_samples_leaf=30, early_stopping=False, random_state=0,
        ).fit(x, y)

    def _scale(self, x):
        return np.maximum(self.scale_model.predict(x), 1e-4)

    def _features(self, bond_id: str, day: int):
        """Features known before `day`: (vector, baseline spread, is_stale) or None."""
        base = self.baseline.spread(bond_id, day)
        if base is None:
            return None
        bond = self.baseline.bonds[bond_id]
        past = [(d, s) for d, s in self.own.get(bond_id, []) if d < day]
        age = day - past[-1][0] if past else 999
        gap = past[-1][1] - base if past else 0.0
        recent = sum(1 for d, _ in past if day - d <= 30)
        vector = [base, gap, age, recent, bond.years, bond.coupon,
                  RATINGS.index(bond.rating), list(SECTORS).index(bond.sector)]
        return vector, base, age > STALE_DAYS

    def _rows(self, start: int, end: int):
        """(features, baseline miss, is_stale) for each trade in [start, end), in time order."""
        rows = []
        for day, bond, spread in self.baseline.history:
            if start <= day < end:
                found = self._features(bond.bond_id, day)
                if found:
                    vector, base, stale = found
                    rows.append((vector, spread - base, stale))
        return rows

    def quote_many(self, bond_ids, day: int) -> dict:
        """Quotes for several bonds. None means refused: no evidence, or range too wide."""
        found = {b: self._features(b, day) for b in bond_ids}
        known = [b for b in bond_ids if found[b]]
        out = {b: None for b in bond_ids}
        if not known:
            return out
        x = np.array([found[b][0] for b in known])
        spreads = np.array([found[b][1] for b in known]) + self.mean_model.predict(x)
        for b, spread, scale in zip(known, spreads, self._scale(x)):
            stale = found[b][2]
            bond = self.baseline.bonds[b]
            years = bond.years - day / 365
            gov = govt_yield(years, self.baseline.level[day])
            half = self.q[stale] * scale * self.widening(day)
            price, low, high = (clean_price(bond.coupon, gov + s, years)
                                for s in (spread, spread + half, spread - half))
            if high - low > REFUSE_WIDTH:
                continue
            status = "LOW_CONFIDENCE" if high - low > LOW_CONFIDENCE_WIDTH else "OK"
            out[b] = Quote(price, low, high, stale, status)
        return out

    def quote(self, bond_id: str, day: int):
        return self.quote_many([bond_id], day)[bond_id]

    def price(self, bond_id: str, day: int):
        q = self.quote(bond_id, day)
        return q.price if q else None
