"""Synthetic bond market with a known (hidden) true price for every bond."""
from dataclasses import dataclass

import numpy as np

from .pricing import clean_price

RATINGS = ("AAA", "AA", "A", "BBB")
BASE_SPREAD = {"AAA": 0.0060, "AA": 0.0100, "A": 0.0170, "BBB": 0.0300}
SECTORS = {"PSU": -0.0015, "Bank": 0.0000, "NBFC": 0.0045, "Infra": 0.0030}


@dataclass(frozen=True)
class Bond:
    bond_id: str
    rating: str
    sector: str
    coupon: float
    years: float
    liquidity: float  # 0 = almost never trades, 1 = trades daily


@dataclass(frozen=True)
class Trade:
    bond_id: str
    day: int
    price: float


@dataclass(frozen=True)
class Market:
    bonds: list
    trades: list
    true_price: dict  # (bond_id, day) -> price. For evaluation only, never a model input.
    days: int
    govt_level: tuple  # observable government rate level, one per day


def govt_yield(years: float, level: float) -> float:
    """Upward-sloping government curve."""
    return level + 0.008 * (1 - np.exp(-years / 4))


def generate_market(n_bonds: int = 300, days: int = 120, seed: int = 42,
                    shock_day: int | None = None, shock_size: float = 1.4,
                    trade_rate: float = 1.0) -> Market:
    """shock_day: credit spreads jump by shock_size from that day. trade_rate < 1: thinner market."""
    if n_bonds <= 0 or days <= 0:
        raise ValueError("n_bonds and days must be positive")
    rng = np.random.default_rng(seed)

    # Shared daily moves: rate level and credit conditions (random walks).
    level = 0.065 + np.cumsum(rng.normal(0, 0.0003, days))
    credit = np.exp(np.cumsum(rng.normal(0, 0.01, days)))

    if shock_day is not None:
        credit[shock_day:] *= shock_size

    bonds, trades, truth = [], [], {}
    for i in range(n_bonds):
        rating = str(rng.choice(RATINGS, p=[0.30, 0.30, 0.25, 0.15]))
        sector = str(rng.choice(list(SECTORS)))
        years = float(rng.uniform(1, 10))
        liquidity = float(rng.beta(1.2, 4))
        spread = (BASE_SPREAD[rating] + SECTORS[sector] + 0.0004 * years
                  + 0.006 * (1 - liquidity))       # illiquidity premium
        own = rng.normal(0, 0.0015)                # issuer-specific, unobserved
        coupon = round(float(govt_yield(years, 0.065) + spread + own), 4)
        bond = Bond(f"BOND{i:04d}", rating, sector, coupon, years, liquidity)
        bonds.append(bond)

        for day in range(days):
            own += rng.normal(0, 0.0001)
            remaining = years - day / 365
            ytm = govt_yield(remaining, level[day]) + spread * credit[day] + own
            price = clean_price(coupon, ytm, remaining)
            truth[(bond.bond_id, day)] = price
            if rng.random() < (0.005 + 0.6 * liquidity ** 2) * trade_rate:
                noise = rng.normal(0, 0.05 + 0.40 * (1 - liquidity))
                trades.append(Trade(bond.bond_id, day, round(float(price + noise), 4)))

    trades.sort(key=lambda t: (t.day, t.bond_id))
    return Market(bonds, trades, truth, days, tuple(float(x) for x in level))
