"""EMA and MACD, written out by hand instead of using pandas_ta.

pandas_ta is not maintained anymore and doesn't install cleanly with newer numpy,
and both indicators are only a few lines anyway.
"""
import pandas as pd


def ema(series, span):
    """Exponential moving average with alpha = 2 / (span + 1).

    ema[t] = alpha * price[t] + (1 - alpha) * ema[t-1]

    The first span-1 values are NaN on purpose, so nothing trades on an average
    that hasn't seen enough data yet.
    """
    return series.ewm(span=span, adjust=False, min_periods=span).mean()


def macd(close, fast=12, slow=26, signal=9):
    """MACD line, signal line and histogram.

    macd line   = EMA(fast) - EMA(slow)
    signal line = EMA(signal) of the macd line
    histogram   = macd line - signal line
    """
    macd_line = ema(close, fast) - ema(close, slow)
    signal_line = ema(macd_line, signal)
    return pd.DataFrame(
        {"macd": macd_line, "signal": signal_line, "hist": macd_line - signal_line}
    )
