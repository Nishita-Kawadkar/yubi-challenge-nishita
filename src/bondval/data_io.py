"""Load and save market data as CSV, so the model can run on data it did not generate."""
import csv
import math
from pathlib import Path

from .market import RATINGS, SECTORS, Bond, Market, Trade, govt_yield
from .pricing import yield_from_price


def _read(path: Path, columns):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = set(columns) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path.name}: missing columns {sorted(missing)}")
        return list(reader)


def load_market(folder) -> tuple:
    """Return (market, number of trades rejected). Bad bonds or curve rows raise ValueError."""
    folder = Path(folder)
    curve = _read(folder / "curve.csv", ["day", "level"])
    if [int(r["day"]) for r in curve] != list(range(len(curve))):
        raise ValueError("curve.csv: days must be 0, 1, 2, ... with no gaps")
    level = tuple(float(r["level"]) for r in curve)
    if not all(math.isfinite(v) and -0.05 < v < 0.5 for v in level):
        raise ValueError("curve.csv: level must be a decimal rate, e.g. 0.065")

    bonds = {}
    for r in _read(folder / "bonds.csv", ["bond_id", "rating", "sector", "coupon", "years"]):
        coupon, years = float(r["coupon"]), float(r["years"])
        if r["rating"] not in RATINGS or r["sector"] not in SECTORS:
            raise ValueError(f"bonds.csv: unknown rating or sector for {r['bond_id']}")
        if r["bond_id"] in bonds:
            raise ValueError(f"bonds.csv: duplicate bond {r['bond_id']}")
        if not (0 <= coupon < 0.5 and len(level) / 365 < years < 100):
            raise ValueError(f"bonds.csv: bad coupon, or {r['bond_id']} matures inside the data")
        bonds[r["bond_id"]] = Bond(r["bond_id"], r["rating"], r["sector"], coupon, years, 0.0)

    trades, rejected = [], 0
    for r in _read(folder / "trades.csv", ["bond_id", "day", "price"]):
        try:
            bond, day, price = bonds[r["bond_id"]], int(r["day"]), float(r["price"])
            if not (0 <= day < len(level) and math.isfinite(price) and price > 0):
                raise ValueError("out of range")
            years = bond.years - day / 365
            spread = yield_from_price(price, bond.coupon, years) - govt_yield(years, level[day])
            if not -0.05 < spread < 0.30:
                raise ValueError("implausible spread")
        except (KeyError, ValueError, TypeError):
            rejected += 1
            continue
        trades.append(Trade(bond.bond_id, day, price))
    trades.sort(key=lambda t: (t.day, t.bond_id))
    return Market(list(bonds.values()), trades, {}, len(level), level), rejected


def save_market(market: Market, folder) -> None:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    tables = {
        "curve.csv": (["day", "level"], enumerate(market.govt_level)),
        "bonds.csv": (["bond_id", "rating", "sector", "coupon", "years"],
                      ((b.bond_id, b.rating, b.sector, b.coupon, b.years) for b in market.bonds)),
        "trades.csv": (["bond_id", "day", "price"],
                       ((t.bond_id, t.day, t.price) for t in market.trades)),
    }
    for name, (header, rows) in tables.items():
        with open(folder / name, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(header)
            writer.writerows(rows)
