import numpy as np
import pandas as pd
import pytest

from moneymatrix.data import load_prices
from moneymatrix.indicators import ema, macd
from moneymatrix.signals import all_targets, stock_signals, stock_target


def dip_then_recover(n=400):
    """long uptrend, a short pullback, then the uptrend continues"""
    t = np.arange(n, dtype=float)
    price = 100 + 0.3 * t
    price[300:320] -= np.linspace(0, 12, 20)   # pullback
    price[320:] -= 12 - np.linspace(0, 12, n - 320).clip(max=12)  # recovery
    return pd.Series(price, index=pd.bdate_range("2020-01-01", periods=n))


def test_signal_values():
    s = stock_signals(dip_then_recover())
    assert set(s.unique()) <= {-1, 0, 1}


def test_buy_after_pullback_in_uptrend():
    s = stock_signals(dip_then_recover())
    buys = s[s == 1].index
    assert len(buys) >= 1
    # the buy should come after the pullback starts, not during the warm up
    assert buys[0] >= s.index[300]


def test_no_signals_during_warmup():
    s = stock_signals(dip_then_recover(), ema_len=200)
    assert (s.iloc[:199] == 0).all()


def random_walk(seed=3, n=800):
    rng = np.random.default_rng(seed)
    return pd.Series(100 * np.exp(rng.normal(0, 0.02, n).cumsum()),
                     index=pd.bdate_range("2015-01-01", periods=n))


@pytest.mark.parametrize("rules", ["v2", "original"])
def test_never_hold_below_ema(rules):
    close = random_walk()
    hold = stock_target(close, rules=rules)
    below = close < ema(close, 200)
    assert not (hold.astype(bool) & below).any()


def test_v2_buys_include_original_buys():
    """v2 only drops the "MACD below zero" condition, so every original buy is
    also a v2 buy, and v2 can buy when MACD is above zero."""
    buys_above_zero = 0
    for seed in range(5):
        close = random_walk(seed)
        old = stock_signals(close, rules="original") == 1
        new = stock_signals(close, rules="v2") == 1
        assert not (old & ~new).any()
        buys_above_zero += (new & (macd(close)["macd"] >= 0)).sum()
    assert buys_above_zero > 0


def test_v2_sells_on_first_close_below_ema():
    close = random_walk(1)
    s = stock_signals(close, rules="v2")
    below = close < ema(close, 200)
    first_below = below & ~below.shift(1, fill_value=False)
    assert (s[first_below] == -1).all()
    assert (s[s == -1].index == first_below[first_below].index).all()


def test_unknown_rules():
    with pytest.raises(ValueError):
        stock_signals(random_walk(), rules="v3")


@pytest.mark.parametrize("rules", ["v2", "original"])
def test_targets_dont_use_future_data(rules):
    """The main look-ahead check: if the signal on day t used anything after t,
    cutting the data off at t would change it. So compute the targets on the full
    data and on data cut at a few dates, and they must agree."""
    try:
        prices = load_prices()
    except FileNotFoundError:
        pytest.skip("no data file")
    full = all_targets(prices, rules=rules)
    for cut in ["2019-06-28", "2021-03-15", "2023-11-01"]:
        part = all_targets(prices.loc[:cut], rules=rules)
        pd.testing.assert_frame_equal(part, full.loc[:cut])
