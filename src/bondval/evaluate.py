"""Score an estimator against the hidden true prices."""
import numpy as np


def evaluate(market, model, start_day: int = 60, step: int = 5) -> dict:
    """Return {group: (count, mean absolute error, 90th percentile error)}."""
    errors = {"all": [], "traded in last 7 days": [], "stale (no recent trade)": []}
    traded = {(t.bond_id, t.day) for t in market.trades}
    for day in range(start_day, market.days, step):
        for bond in market.bonds:
            estimate = model.price(bond.bond_id, day)
            if estimate is None:
                continue
            error = abs(estimate - market.true_price[(bond.bond_id, day)])
            recent = any((bond.bond_id, d) in traded for d in range(day - 7, day))
            errors["all"].append(error)
            errors["traded in last 7 days" if recent else "stale (no recent trade)"].append(error)
    return {k: (len(v), float(np.mean(v)), float(np.percentile(v, 90))) for k, v in errors.items() if v}
