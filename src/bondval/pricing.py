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
