import csv

import pytest

from bondval.cli import quote_folder
from bondval.data_io import load_market, save_market
from bondval.market import generate_market


@pytest.fixture
def folder(tmp_path):
    save_market(generate_market(seed=11), tmp_path)
    return tmp_path


def test_round_trip(folder):
    market, rejected = load_market(folder)
    original = generate_market(seed=11)
    assert rejected == 0 and market.trades == original.trades


def test_bad_trades_are_rejected_not_fatal(folder):
    with open(folder / "trades.csv", "a", newline="") as f:
        csv.writer(f).writerows([["NOPE", 5, 100], ["BOND0000", 5, -1], ["BOND0000", 5, "abc"],
                                 ["BOND0000", 999, 100], ["BOND0000", 5, "nan"], ["BOND0000", 5, 100000]])
    _, count, rejected = quote_folder(folder)
    assert (count, rejected) == (300, 6)


def test_unknown_rating_rejected(folder):
    with open(folder / "bonds.csv", "a", newline="") as f:
        csv.writer(f).writerow(["X", "ZZZ", "Bank", 0.08, 5])
    with pytest.raises(ValueError):
        load_market(folder)


def test_missing_column_rejected(folder):
    (folder / "curve.csv").write_text("day\n0\n")
    with pytest.raises(ValueError):
        load_market(folder)


def test_works_on_a_different_history_length(tmp_path):
    save_market(generate_market(n_bonds=200, days=200, seed=5), tmp_path)
    assert quote_folder(tmp_path)[1] == 200
