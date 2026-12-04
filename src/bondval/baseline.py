"""Baseline: weighted average of recent spreads on this bond and similar bonds."""
from .market import Market, govt_yield
from .pricing import clean_price, yield_from_price

HALF_LIFE_DAYS = 10
WINDOW_DAYS = 45
OWN_BOND_WEIGHT = 20.0


class Baseline:
    def __init__(self, market: Market):
        self.level = market.govt_level
        self.bonds = {b.bond_id: b for b in market.bonds}
        self.history = []  # (day, bond, spread over government curve)
        for t in market.trades:
            bond = self.bonds[t.bond_id]
            years = bond.years - t.day / 365
            spread = yield_from_price(t.price, bond.coupon, years) - govt_yield(years, self.level[t.day])
            self.history.append((t.day, bond, spread))

    def spread(self, bond_id: str, day: int):
        """Estimated spread using only trades BEFORE `day`; None if there is no evidence."""
        target = self.bonds[bond_id]
        total = weight_sum = 0.0
        for trade_day, peer, spread in self.history:
            age = day - trade_day
            if not 0 < age <= WINDOW_DAYS:
                continue
            if peer.bond_id == bond_id:
                similarity = OWN_BOND_WEIGHT
            elif peer.rating == target.rating:
                similarity = 1.0 if peer.sector == target.sector else 0.2
                similarity /= 1 + abs(peer.years - target.years)
            else:
                continue
            weight = similarity * 0.5 ** (age / HALF_LIFE_DAYS)
            total += weight * spread
            weight_sum += weight
        return total / weight_sum if weight_sum else None

    def price(self, bond_id: str, day: int):
        spread = self.spread(bond_id, day)
        if spread is None:
            return None  # refuse to quote
        bond = self.bonds[bond_id]
        years = bond.years - day / 365
        return clean_price(bond.coupon, govt_yield(years, self.level[day]) + spread, years)
