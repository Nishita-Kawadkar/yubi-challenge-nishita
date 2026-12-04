"""Run: python -m bondval"""
from .baseline import Baseline
from .evaluate import evaluate, evaluate_ranges
from .market import generate_market
from .model import ValuationModel, split_days


def main() -> None:
    market = generate_market()
    model = ValuationModel(market)
    print("SYNTHETIC DATA - not real market prices")
    print(f"Bonds: {len(market.bonds)}   Days: {market.days}   Trades: {len(market.trades)}")

    print(f"\nTest period: days {split_days(market.days)[2]}-{market.days - 1}. Errors are per 100 face value.")
    base = evaluate(market, Baseline(market), start_day=split_days(market.days)[2], step=1)
    print(f"  Baseline mean error: {base['all'][1]:.3f}")
    print("  Model:  group   quotes  mean_error  truth_in_90%_range  median_width")
    for name, (count, error, covered, width) in evaluate_ranges(market, model).items():
        print(f"          {name:<7} {count:<7} {error:<11.3f} {covered:<19.1%} {width:.2f}")

    print(f"\nSample quotes for day {market.days - 1}:")
    for bond in market.bonds[:5]:
        q = model.quote(bond.bond_id, market.days - 1)
        if q is None:
            print(f"  {bond.bond_id}: no quote (not enough evidence)")
        else:
            print(f"  {bond.bond_id} {bond.rating:<3} {q.price:7.2f}  range {q.low:.2f} - {q.high:.2f}"
                  f"  {'stale' if q.stale else 'fresh'}")


if __name__ == "__main__":
    main()
