import numpy as np
import pandas as pd

from moneymatrix.indicators import ema, macd


def slow_ema(values, span):
    """plain loop version to check the pandas one against"""
    alpha = 2 / (span + 1)
    out = [values[0]]
    for v in values[1:]:
        out.append(alpha * v + (1 - alpha) * out[-1])
    out = np.array(out)
    out[: span - 1] = np.nan
    return out


def test_ema_matches_loop():
    rng = np.random.default_rng(0)
    prices = pd.Series(100 + rng.normal(0, 1, 300).cumsum())
    np.testing.assert_allclose(ema(prices, 20).to_numpy(), slow_ema(prices.to_numpy(), 20))


def test_ema_warmup_is_nan():
    s = pd.Series(np.arange(1.0, 51.0))
    e = ema(s, 10)
    assert e.iloc[:9].isna().all()
    assert e.iloc[9:].notna().all()


def test_ema_of_constant_is_constant():
    s = pd.Series([5.0] * 40)
    assert np.allclose(ema(s, 10).dropna(), 5.0)


def test_macd_parts_add_up():
    rng = np.random.default_rng(1)
    s = pd.Series(50 + rng.normal(0, 1, 200).cumsum())
    m = macd(s)
    np.testing.assert_allclose(m["hist"], m["macd"] - m["signal"])
    np.testing.assert_allclose(m["macd"], ema(s, 12) - ema(s, 26))


def test_macd_positive_in_steady_uptrend():
    s = pd.Series(np.linspace(10, 50, 200))
    assert (macd(s)["macd"].dropna() > 0).all()
