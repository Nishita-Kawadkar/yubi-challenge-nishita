from dataclasses import replace

import pytest

from bondval.demo import render
from bondval.evaluate import evaluate_ranges
from bondval.market import generate_market
from bondval.model import LOW_CONFIDENCE_WIDTH, REFUSE_WIDTH, ValuationModel


@pytest.fixture(scope="module")
def shocked():
    return generate_market(shock_day=100)


def test_adaptive_widening_helps_after_shock(shocked):
    static = evaluate_ranges(shocked, ValuationModel(shocked, adaptive=False), start_day=105)
    adaptive = evaluate_ranges(shocked, ValuationModel(shocked), start_day=105)
    assert adaptive["all"][2] > static["all"][2] + 0.15


def test_widening_uses_only_past_trades(shocked):
    cut = replace(shocked, trades=[t for t in shocked.trades if t.day < 108])
    assert ValuationModel(cut).widening(108) == ValuationModel(shocked).widening(108)


def test_status_and_refusal_limits(shocked):
    model = ValuationModel(shocked)
    for q in model.quote_many([b.bond_id for b in shocked.bonds], 110).values():
        if q:
            width = q.high - q.low
            assert width <= REFUSE_WIDTH
            assert (q.status == "LOW_CONFIDENCE") == (width > LOW_CONFIDENCE_WIDTH)


def test_demo_renders():
    assert "Synthetic data" in render(limit=5)
