"""Signal generation: MACD crossover + EMA-200 trend filter.

Idea: buy a stock that is in a long term uptrend (price above its 200 day EMA)
right after a short term dip ends (MACD crosses above its signal line while
still below zero). Get out when the trend breaks.

Everything here is computed with data up to and including day t. The one day
delay (decide at the close, trade later) is handled by the backtester, not here.
"""
import numpy as np
import pandas as pd

from .indicators import ema, macd

DEFAULT_PARAMS = {"ema_len": 200, "fast": 12, "slow": 26, "signal": 9}


def stock_signals(close, ema_len=200, fast=12, slow=26, signal=9):
    """Buy (1) / Sell (-1) / Hold (0) for a single stock.

    Buy : MACD crosses up through the signal line, MACD < 0, close > EMA
    Sell: MACD crosses down through the signal line, MACD > 0, close < EMA
    """
    trend = ema(close, ema_len)
    m = macd(close, fast, slow, signal)

    diff = m["macd"] - m["signal"]
    # comparisons with NaN are False, so there are no fake crosses during warm up
    cross_up = (diff > 0) & (diff.shift(1) <= 0)
    cross_down = (diff < 0) & (diff.shift(1) >= 0)

    buy = cross_up & (m["macd"] < 0) & (close > trend)
    sell = cross_down & (m["macd"] > 0) & (close < trend)

    out = pd.Series(0, index=close.index, dtype=int)
    out[buy] = 1
    out[sell] = -1
    return out


def stock_target(close, ema_len=200, fast=12, slow=26, signal=9):
    """1 if we want to hold the stock at the end of day t, else 0.

    - after a buy signal we stay long until a sell signal (forward fill)
    - risk filter: never hold while the close is below the EMA, even if there
      was no sell signal. we are back in once price recovers above the EMA,
      as long as the last signal was a buy.
    """
    events = stock_signals(close, ema_len, fast, slow, signal)
    last_event = events.replace(0, np.nan).ffill().fillna(0)
    below_trend = close < ema(close, ema_len)  # NaN during warm up -> False
    hold = (last_event == 1) & ~below_trend
    return hold.astype(int)


def all_signals(prices, **params):
    """Buy/Sell/Hold table for every stock (what the problem statement asks for)."""
    p = {**DEFAULT_PARAMS, **params}
    return pd.DataFrame({t: stock_signals(prices[t], **p) for t in prices.columns})


def all_targets(prices, **params):
    """0/1 hold flags for every stock, same shape as prices."""
    p = {**DEFAULT_PARAMS, **params}
    return pd.DataFrame({t: stock_target(prices[t], **p) for t in prices.columns})
