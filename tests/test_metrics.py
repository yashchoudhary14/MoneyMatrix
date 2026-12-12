import numpy as np
import pandas as pd
import pytest

from moneymatrix.metrics import cagr, daily_returns, drawdown, sharpe


def test_drawdown_example_from_problem_statement():
    # start at 100, go to 150, drop to 75 -> max drawdown is -50%
    eq = pd.Series([100, 150, 75, 90], index=pd.bdate_range("2020-01-01", periods=4))
    assert drawdown(eq).min() == pytest.approx(-0.5)


def test_drawdown_counts_starting_capital():
    # never above the starting capital, so the drop is measured from 100
    eq = pd.Series([95, 80, 90], index=pd.bdate_range("2020-01-01", periods=3))
    assert drawdown(eq, capital=100).min() == pytest.approx(-0.2)


def test_cagr_doubling_in_two_years():
    idx = pd.DatetimeIndex(["2020-01-01", "2022-01-01"])
    eq = pd.Series([100.0, 200.0], index=idx)
    # 2 calendar years (731 days) -> about 41.4% a year
    assert cagr(eq, 100) == pytest.approx(2 ** (365.25 / 731) - 1)


def test_first_return_uses_capital():
    eq = pd.Series([99.0, 110.0], index=pd.bdate_range("2020-01-01", periods=2))
    r = daily_returns(eq, 100)
    assert r.iloc[0] == pytest.approx(-0.01)
    assert r.iloc[1] == pytest.approx(110 / 99 - 1)


def test_sharpe_sign_and_scale():
    rng = np.random.default_rng(0)
    r = pd.Series(rng.normal(0.001, 0.01, 5000))
    s = sharpe(r, rf=0.0)
    # true value is 0.001/0.01*sqrt(252) ~ 1.59
    assert s == pytest.approx(0.1 * np.sqrt(252), abs=0.3)
    assert sharpe(-r, rf=0.0) < 0
