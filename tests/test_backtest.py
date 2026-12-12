import numpy as np
import pandas as pd
import pytest

from moneymatrix.backtest import buy_and_hold, first_trading_days, run_backtest

DAYS = pd.bdate_range("2020-01-01", "2020-12-31")


def flat_prices(n_stocks=2, price=10.0):
    return pd.DataFrame(price, index=DAYS, columns=[f"S{i}" for i in range(n_stocks)])


def test_first_trading_days():
    idx = pd.DatetimeIndex(["2020-01-02", "2020-01-03", "2020-02-03", "2020-02-04", "2020-03-02"])
    assert list(first_trading_days(idx)) == list(pd.DatetimeIndex(["2020-01-02", "2020-02-03", "2020-03-02"]))


def test_no_trades_means_no_change():
    p = flat_prices()
    res = run_backtest(p, p * 0, capital=1000)
    assert np.allclose(res.equity, 1000)
    assert res.costs.sum() == 0


def test_only_costs_when_prices_flat():
    p = flat_prices()
    res = run_backtest(p, p * 0 + 1, capital=1000, cost=0.001)
    # bought once at the start, prices never move -> lose exactly the fee
    assert res.equity.iloc[-1] == pytest.approx(1000 - res.costs.sum())
    assert res.costs.sum() == pytest.approx(1000 * 0.001, rel=1e-2)


def test_cash_never_negative():
    rng = np.random.default_rng(0)
    p = pd.DataFrame(np.exp(rng.normal(0, 0.02, (len(DAYS), 4)).cumsum(axis=0)) * 50,
                     index=DAYS, columns=list("ABCD"))
    t = pd.DataFrame(rng.integers(0, 2, p.shape), index=DAYS, columns=p.columns)
    res = run_backtest(p, t, cost=0.001)
    assert res.cash.min() > -1e-6


def test_trades_only_on_first_day_of_month():
    rng = np.random.default_rng(1)
    p = flat_prices(3)
    t = pd.DataFrame(rng.integers(0, 2, p.shape), index=DAYS, columns=p.columns)
    res = run_backtest(p, t)
    assert set(res.turnover.index) <= set(first_trading_days(DAYS))
    assert len(res.turnover) == 12


def test_uses_previous_close_decision():
    """A target that only turns on ON the first day of March must not be traded
    in March, because at the previous close we didn't know about it yet."""
    p = flat_prices(1)
    t = pd.DataFrame(0, index=DAYS, columns=p.columns)
    t.loc["2020-03-02":, "S0"] = 1  # 2020-03-02 is the first trading day of March
    res = run_backtest(p, t)
    assert res.holdings.loc["2020-03-02", "S0"] == 0
    assert res.holdings.loc["2020-04-01", "S0"] > 0


def test_split_vs_fixed_sizing():
    p = flat_prices(4)
    t = pd.DataFrame(0, index=DAYS, columns=p.columns)
    t["S0"] = 1  # only one stock wanted
    split = run_backtest(p, t, capital=1000, cost=0, sizing="split")
    fixed = run_backtest(p, t, capital=1000, cost=0, sizing="fixed")
    # first buy is in February (there is no "previous close" before Jan 1)
    assert split.holdings.loc["2020-02-03", "S0"] * 10 == pytest.approx(1000)  # all in
    assert fixed.holdings.loc["2020-02-03", "S0"] * 10 == pytest.approx(250)   # 1/4 in, rest cash
    assert fixed.cash.iloc[-1] == pytest.approx(750)


def test_nothing_traded_on_very_first_day():
    p = flat_prices(2)
    res = run_backtest(p, p * 0 + 1)
    assert (res.holdings.iloc[0] == 0).all()


def test_one_stock_doubles():
    # data starts in December so there is a decision ready for the first day of January
    days = pd.bdate_range("2019-12-02", "2020-12-31")
    prices = pd.DataFrame({"A": np.linspace(9, 20, len(days))}, index=days)
    t = prices * 0 + 1
    res = run_backtest(prices, t, start="2020-01-01", capital=1000, cost=0)
    # buys on the first day of 2020 and holds, monthly rebalances of one stock don't trade
    growth = prices["A"].iloc[-1] / prices.loc["2020-01-01":, "A"].iloc[0]
    assert res.equity.iloc[-1] == pytest.approx(1000 * growth)


def test_buy_and_hold_never_trades_again():
    rng = np.random.default_rng(2)
    p = pd.DataFrame(np.exp(rng.normal(0, 0.01, (len(DAYS), 3)).cumsum(axis=0)) * 20,
                     index=DAYS, columns=list("XYZ"))
    res = buy_and_hold(p, capital=900, cost=0)
    # same number of shares the whole time, so value is just shares @ prices
    shares = res.holdings.iloc[0].to_numpy()
    assert np.allclose(res.equity, p.to_numpy() @ shares)
    assert np.allclose(shares * p.iloc[0].to_numpy(), 300)
