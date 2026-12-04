import pytest

from bondval.market import generate_market


@pytest.fixture(scope="module")
def market():
    return generate_market(n_bonds=100, days=60, seed=1)


def test_same_seed_same_market(market):
    again = generate_market(n_bonds=100, days=60, seed=1)
    assert again.trades == market.trades and again.bonds == market.bonds


def test_different_seed_different_market(market):
    assert generate_market(n_bonds=100, days=60, seed=2).trades != market.trades


def test_prices_are_sane(market):
    assert all(50 < p < 150 for p in market.true_price.values())
    assert all(50 < t.price < 150 for t in market.trades)


def test_liquid_bonds_trade_more(market):
    count = {b.bond_id: 0 for b in market.bonds}
    for t in market.trades:
        count[t.bond_id] += 1
    ranked = sorted(market.bonds, key=lambda b: b.liquidity)
    assert sum(count[b.bond_id] for b in ranked[-25:]) > sum(count[b.bond_id] for b in ranked[:25])


def test_empty_market_rejected():
    with pytest.raises(ValueError):
        generate_market(n_bonds=0)
