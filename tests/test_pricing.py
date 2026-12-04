import pytest

from bondval.pricing import clean_price, yield_from_price


def test_par_bond_prices_at_100():
    assert clean_price(0.08, 0.08, 5.0) == pytest.approx(100.0)


def test_price_falls_when_yield_rises():
    prices = [clean_price(0.08, y, 7.3) for y in (0.05, 0.08, 0.11)]
    assert prices[0] > prices[1] > prices[2]


def test_known_zero_coupon_value():
    assert clean_price(0.0, 0.10, 2.0) == pytest.approx(100 / 1.05 ** 4)


@pytest.mark.parametrize("years,freq", [(0, 2), (-1, 2), (5, 0)])
def test_bad_inputs_rejected(years, freq):
    with pytest.raises(ValueError):
        clean_price(0.08, 0.08, years, freq)


@pytest.mark.parametrize("ytm", [0.01, 0.075, 0.25])
def test_yield_round_trip(ytm):
    price = clean_price(0.08, ytm, 6.7)
    assert yield_from_price(price, 0.08, 6.7) == pytest.approx(ytm, abs=1e-9)


def test_impossible_price_rejected():
    with pytest.raises(ValueError):
        yield_from_price(-5, 0.08, 5)
