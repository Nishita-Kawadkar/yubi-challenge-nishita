"""Run: python -m bondval.stress  (how the model behaves when conditions turn bad)."""
from dataclasses import replace

from .evaluate import evaluate_ranges
from .market import generate_market
from .model import ValuationModel, split_days


def scenarios(seed: int = 42):
    base = generate_market(seed=seed)
    bad = [replace(t, price=t.price + 10) if i % 50 == 0 else t for i, t in enumerate(base.trades)]
    yield "normal", base
    yield "spread shock on day 100", generate_market(seed=seed, shock_day=100)
    yield "thin market (40% trades)", generate_market(seed=seed, trade_rate=0.4)
    yield "2% wrong trade prices", replace(base, trades=bad)


def main() -> None:
    days = None
    print("scenario                  adaptive  answered  mean_error  coverage  width")
    for name, market in scenarios():
        days = len(market.bonds) * (market.days - split_days(market.days)[2])
        for adaptive in (False, True):
            result = evaluate_ranges(market, ValuationModel(market, adaptive=adaptive))
            count, error, covered, width = result["all"]
            print(f"{name:<25} {'yes' if adaptive else 'no':<9} {count / days:<9.1%} "
                  f"{error:<11.3f} {covered:<9.1%} {width:.2f}")
    print("coverage and error count answered quotes only; refusals are in 'answered'.")


if __name__ == "__main__":
    main()
