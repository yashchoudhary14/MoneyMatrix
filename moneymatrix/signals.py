"""Signal generation: MACD crossover + EMA-200 trend filter.

Idea: only hold a stock while it is in a long term uptrend (price above its
200 day EMA), use the MACD crossover to time the entry, and get out when the
trend breaks.

Two versions of the rules:

  "original"  the rules from the problem statement. Buy needs the MACD cross to
              happen below zero (a pullback), sell needs a MACD cross above zero
              with price under the EMA.
  "v2"        (default) buy on any MACD cross up while price is above the EMA,
              sell as soon as price closes below the EMA.

Why v2: with the original rules a stock that was sold could only come back
after a MACD cross below zero. In a strong uptrend MACD stays above zero, so
the strategy sat out most of the 2023 rally (NVDA was above its EMA on 97% of
2023 days and was not held until November). See README for the numbers.

Everything here is computed with data up to and including day t. The one day
delay (decide at the close, trade later) is handled by the backtester, not here.
"""
import numpy as np
import pandas as pd

from .indicators import ema, macd

DEFAULT_PARAMS = {"ema_len": 200, "fast": 12, "slow": 26, "signal": 9, "rules": "v2"}


def stock_signals(close, ema_len=200, fast=12, slow=26, signal=9, rules="v2"):
    """Buy (1) / Sell (-1) / Hold (0) for a single stock.

    v2:
      Buy : MACD crosses up through the signal line, close > EMA
      Sell: close drops below the EMA
    original:
      Buy : MACD crosses up through the signal line, MACD < 0, close > EMA
      Sell: MACD crosses down through the signal line, MACD > 0, close < EMA
    """
    trend = ema(close, ema_len)
    m = macd(close, fast, slow, signal)

    diff = m["macd"] - m["signal"]
    # comparisons with NaN are False, so there are no fake crosses during warm up
    cross_up = (diff > 0) & (diff.shift(1) <= 0)
    cross_down = (diff < 0) & (diff.shift(1) >= 0)
    above = close > trend
    below = close < trend

    if rules == "v2":
        buy = cross_up & above
        sell = below & ~below.shift(1, fill_value=False)  # first close under the EMA
    elif rules == "original":
        buy = cross_up & (m["macd"] < 0) & above
        sell = cross_down & (m["macd"] > 0) & below
    else:
        raise ValueError(f"unknown rules {rules!r}, use 'v2' or 'original'")

    out = pd.Series(0, index=close.index, dtype=int)
    out[buy] = 1
    out[sell] = -1
    return out


def stock_target(close, ema_len=200, fast=12, slow=26, signal=9, rules="v2"):
    """1 if we want to hold the stock at the end of day t, else 0.

    - after a buy signal we stay long until a sell signal (forward fill)
    - risk filter: never hold while the close is below the EMA, even if there
      was no sell signal (only matters for the original rules, in v2 being
      below the EMA already is the sell signal)
    """
    events = stock_signals(close, ema_len, fast, slow, signal, rules)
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
