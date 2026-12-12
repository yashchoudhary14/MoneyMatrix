import numpy as np
import pandas as pd
import pytest

from moneymatrix.data import load_prices
from moneymatrix.indicators import ema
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


def test_never_hold_below_ema():
    rng = np.random.default_rng(3)
    close = pd.Series(100 * np.exp(rng.normal(0, 0.02, 800).cumsum()),
                      index=pd.bdate_range("2015-01-01", periods=800))
    hold = stock_target(close)
    below = close < ema(close, 200)
    assert not (hold.astype(bool) & below).any()


def test_targets_dont_use_future_data():
    """The main look-ahead check: if the signal on day t used anything after t,
    cutting the data off at t would change it. So compute the targets on the full
    data and on data cut at a few dates, and they must agree."""
    try:
        prices = load_prices()
    except FileNotFoundError:
        pytest.skip("no data file")
    full = all_targets(prices)
    for cut in ["2019-06-28", "2021-03-15", "2023-11-01"]:
        part = all_targets(prices.loc[:cut])
        pd.testing.assert_frame_equal(part, full.loc[:cut])
