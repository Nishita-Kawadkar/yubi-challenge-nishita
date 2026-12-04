"""Fixed-coupon bond maths (face value 100)."""
import numpy as np


def clean_price(coupon: float, ytm: float, years: float, freq: int = 2) -> float:
    """Clean price from annual coupon and yield (decimals, 0.08 = 8%).

    Simplification: time is a year fraction; day-count conventions are not modelled.
    """
    if years <= 0 or freq <= 0:
        raise ValueError("years and freq must be positive")
    if ytm <= -freq:
        raise ValueError("yield is too negative to discount")
    n = int(np.ceil(years * freq - 1e-9))          # remaining coupons
    times = years - np.arange(n)[::-1] / freq      # payment times in years
    flows = np.full(n, 100 * coupon / freq)
    flows[-1] += 100                               # principal at maturity
    dirty = np.sum(flows * (1 + ytm / freq) ** (-times * freq))
    accrued = 100 * coupon / freq * (1 - times[0] * freq)
    return float(dirty - accrued)


def yield_from_price(price: float, coupon: float, years: float, freq: int = 2) -> float:
    """Invert clean_price by bisection (price falls steadily as yield rises)."""
    low, high = -0.5, 2.0
    if not clean_price(coupon, high, years, freq) <= price <= clean_price(coupon, low, years, freq):
        raise ValueError("price is outside the solvable yield range")
    for _ in range(60):
        mid = (low + high) / 2
        if clean_price(coupon, mid, years, freq) > price:
            low = mid
        else:
            high = mid
    return (low + high) / 2
