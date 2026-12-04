"""Run: python -m bondval.benchmark  (repeat the test on six different markets)."""
from .baseline import Baseline
from .evaluate import evaluate, evaluate_ranges
from .market import generate_market
from .model import ValuationModel, split_days


def main() -> None:
    print("seed  baseline_err  model_err  coverage_fresh  coverage_stale")
    for seed in (42, 1, 2, 3, 4, 5):
        market = generate_market(seed=seed)
        base = evaluate(market, Baseline(market), start_day=split_days(market.days)[2], step=2)
        ours = evaluate_ranges(market, ValuationModel(market), step=2)
        print(f"{seed:<5} {base['all'][1]:<13.3f} {ours['all'][1]:<10.3f} "
              f"{ours['fresh'][2]:<15.1%} {ours['stale'][2]:.1%}")


if __name__ == "__main__":
    main()
