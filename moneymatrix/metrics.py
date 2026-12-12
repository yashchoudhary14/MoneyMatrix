"""Performance metrics. Everything is computed from the daily equity curve.

The old notebook computed them from one value per month, which made the max
drawdown look smaller than it really was (e.g. the March 2020 crash happened
inside a month). It also mixed up monthly/daily scaling in a couple of places.
"""
import numpy as np
import pandas as pd

TRADING_DAYS = 252
RISK_FREE = 0.02  # rough average 3 month T-bill yield over 2018-2024


def daily_returns(equity, capital):
    """Daily returns, where the first day is measured against the starting capital."""
    prev = equity.shift(1)
    prev.iloc[0] = capital
    return equity / prev - 1


def drawdown(equity, capital=None):
    """Drop from the running peak, as a fraction (-0.2 = 20% below the peak)."""
    peak = equity.cummax()
    if capital is not None:
        peak = peak.clip(lower=capital)
    return equity / peak - 1


def n_years(equity):
    return (equity.index[-1] - equity.index[0]).days / 365.25


def cagr(equity, capital):
    return (equity.iloc[-1] / capital) ** (1 / n_years(equity)) - 1


def sharpe(returns, rf=RISK_FREE):
    excess = returns - rf / TRADING_DAYS
    if returns.std() == 0:
        return np.nan
    return excess.mean() / returns.std() * np.sqrt(TRADING_DAYS)


def rolling_sharpe(returns, window=126, rf=RISK_FREE):
    """Rolling Sharpe, 126 trading days is about 6 months."""
    excess = returns - rf / TRADING_DAYS
    return excess.rolling(window).mean() / returns.rolling(window).std() * np.sqrt(TRADING_DAYS)


def monthly_returns(equity, capital):
    month_end = equity.resample("ME").last()
    prev = month_end.shift(1)
    prev.iloc[0] = capital
    return month_end / prev - 1


def yearly_returns(result):
    """Return in each calendar year (the first year is measured from the starting capital)."""
    year_end = result.equity.resample("YE").last()
    start = pd.concat([pd.Series([result.capital]), year_end.iloc[:-1]]).to_numpy()
    out = year_end / start - 1
    out.index = pd.Index(out.index.year, name="Year")
    return out


def summary(result, rf=RISK_FREE):
    """All the numbers the problem statement asks for, plus a few extras."""
    eq, cap = result.equity, result.capital
    r = daily_returns(eq, cap)
    ann_ret = cagr(eq, cap)
    mdd = drawdown(eq, cap).min()
    months = monthly_returns(eq, cap)

    # fraction of days with money in the market
    invested = 1 - (result.cash / eq).clip(lower=0, upper=1)

    return {
        "Total return": eq.iloc[-1] / cap - 1,
        "Annualised return": ann_ret,
        "Annualised volatility": r.std() * np.sqrt(TRADING_DAYS),
        "Sharpe ratio": sharpe(r, rf),
        "Max drawdown": mdd,
        "Calmar ratio": ann_ret / abs(mdd) if mdd < 0 else np.nan,
        "Positive months": (months > 0).mean(),
        # sum / number of months, so buy and hold (one trade on day 1) comes out small
        "Avg monthly turnover": result.turnover.sum() / len(months),
        "Total costs paid": result.costs.sum(),
        "Avg % invested": invested.mean(),
    }


def summary_table(results, rf=RISK_FREE):
    """dict of name -> BacktestResult  ->  DataFrame with one column per result."""
    return pd.DataFrame({name: summary(res, rf) for name, res in results.items()})


def format_table(table):
    """Pretty print version of summary_table (percentages, rounding)."""
    pct_rows = ["Total return", "Annualised return", "Annualised volatility",
                "Max drawdown", "Positive months", "Avg monthly turnover", "Avg % invested"]
    out = table.astype(object).copy()
    for row in out.index:
        for col in out.columns:
            v = table.loc[row, col]
            if row in pct_rows:
                out.loc[row, col] = f"{v:.1%}"
            elif row == "Total costs paid":
                out.loc[row, col] = f"${v:,.0f}"
            else:
                out.loc[row, col] = f"{v:.2f}"
    return out
