from dataclasses import replace

import pytest

from bondval.baseline import Baseline
from bondval.evaluate import evaluate
from bondval.market import generate_market


@pytest.fixture(scope="module")
def market():
    return generate_market(n_bonds=100, days=90, seed=3)


def test_no_look_ahead(market):
    """Deleting today's and future trades must not change today's price."""
    past_only = replace(market, trades=[t for t in market.trades if t.day < 60])
    full, cut = Baseline(market), Baseline(past_only)
    for bond in market.bonds:
        assert full.price(bond.bond_id, 60) == cut.price(bond.bond_id, 60)


def test_refuses_without_evidence(market):
    assert Baseline(replace(market, trades=[])).price(market.bonds[0].bond_id, 60) is None


def test_hidden_truth_is_not_used(market):
    blind = Baseline(replace(market, true_price={}))
    bond_id = market.bonds[0].bond_id
    assert blind.price(bond_id, 60) == Baseline(market).price(bond_id, 60)


def test_error_is_bounded(market):
    _, mean_error, _ = evaluate(market, Baseline(market))["all"]
    assert mean_error < 5.0
