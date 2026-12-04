"""Run: python -m bondval"""
from .market import generate_market


def main() -> None:
    market = generate_market()
    traded = {t.bond_id for t in market.trades}
    last_week = {t.bond_id for t in market.trades if t.day >= market.days - 7}
    print("SYNTHETIC DATA - not real market prices")
    print(f"Bonds: {len(market.bonds)}   Days: {market.days}   Trades: {len(market.trades)}")
    print(f"Bonds that never traded: {len(market.bonds) - len(traded)}")
    print(f"Bonds with no trade in the last 7 days: {len(market.bonds) - len(last_week)}")


if __name__ == "__main__":
    main()
