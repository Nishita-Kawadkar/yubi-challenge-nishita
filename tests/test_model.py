from dataclasses import replace

import pytest

from bondval.evaluate import evaluate_ranges
from bondval.market import generate_market
from bondval.model import ValuationModel, conformal_quantile


@pytest.fixture(scope="module")
def market():
    return generate_market(seed=7)


@pytest.fixture(scope="module")
def model(market):
    return ValuationModel(market)


def test_conformal_quantile_known_values():
    assert conformal_quantile(list(range(1, 20)), 0.90) == 18
    assert conformal_quantile([1, 2, 3], 0.90) == float("inf")


def test_range_always_contains_estimate(market, model):
    quotes = model.quote_many([b.bond_id for b in market.bonds], 100).values()
    assert all(q.low <= q.price <= q.high for q in quotes if q)


def test_future_trades_do_not_change_quote(market, model):
    cut = replace(market, trades=[t for t in market.trades if t.day < 100])
    ids = [b.bond_id for b in market.bonds]
    assert ValuationModel(cut).quote_many(ids, 100) == model.quote_many(ids, 100)


def test_hidden_truth_is_not_used(market, model):
    blind = ValuationModel(replace(market, true_price={}))
    assert blind.quote("BOND0000", 100) == model.quote("BOND0000", 100)


def test_coverage_and_width(market, model):
    result = evaluate_ranges(market, model, step=3)
    assert result["all"][2] >= 0.85             # truth inside the range
    assert result["stale"][3] > result["fresh"][3]  # less data, wider range


def test_too_little_data_rejected(market):
    with pytest.raises(ValueError):
        ValuationModel(replace(market, trades=market.trades[:20]))
