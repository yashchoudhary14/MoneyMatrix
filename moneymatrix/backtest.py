"""Monthly rebalancing backtester.

Rules (from the FEC problem statement):
  - trades only happen at the close of the first trading day of each month
  - the decision for that trade only uses data up to the previous close
    (the last trading day of the month before), so no peeking at the new month
  - every trade pays 10 bps of the traded value
  - equal weight across all the stocks we want to hold, rest stays in cash

The portfolio is marked to market every day (not just on rebalance days) so
drawdowns that happen in the middle of a month are not hidden.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class BacktestResult:
    equity: pd.Series      # portfolio value at every close
    cash: pd.Series        # cash at every close
    holdings: pd.DataFrame  # shares held after each rebalance
    turnover: pd.Series    # traded value / portfolio value, per rebalance
    costs: pd.Series       # transaction costs paid, per rebalance
    capital: float


def first_trading_days(index):
    """First trading day of every month that appears in the index."""
    s = index.to_series()
    return pd.DatetimeIndex(s.groupby(index.to_period("M")).first().values)


def equal_weight_shares(value, prices, current_shares, picks, cost, sizing="split"):
    """Shares to hold so every picked stock gets the same amount of money.

    sizing="split": the whole portfolio is split between the picked stocks
                    (the original rule, 1 pick -> 100% in that stock)
    sizing="fixed": each stock gets 1/N of the portfolio (N = 10 stocks),
                    unused slots stay in cash

    The fee depends on how much we trade, and how much we can invest depends on
    the fee, so we just iterate a few times. It converges almost immediately
    because the cost is tiny. Without this the fee was paid on top of a fully
    invested portfolio and cash went slightly negative (small hidden leverage).
    """
    n = picks.sum()
    if n == 0:
        return np.zeros_like(current_shares)
    if sizing == "split":
        slots = n
    elif sizing == "fixed":
        slots = len(picks)
    else:
        raise ValueError(f"unknown sizing {sizing!r}")

    investable = value
    for _ in range(5):
        new_shares = np.where(picks, investable / slots, 0.0) / prices
        fee = cost * np.abs(new_shares - current_shares) @ prices
        investable = value - fee
    return new_shares


def run_backtest(prices, targets, start=None, end=None, capital=1_000_000, cost=0.001,
                 sizing="split"):
    """Run the monthly strategy.

    prices  : daily adjusted close, one column per stock
    targets : daily 0/1 "want to hold" flags, same shape as prices. The value on
              day t must only use data up to day t (signals.all_targets does this).
    start, end : backtest window. prices/targets can start earlier for warm up.
    cost    : transaction cost as a fraction (0.001 = 10 bps)
    sizing  : "split" or "fixed", see equal_weight_shares
    """
    targets = targets.reindex(index=prices.index, columns=prices.columns).fillna(0)
    # decision for day t = target at the previous close
    decision = targets.shift(1).fillna(0)

    px = prices.loc[start:end]
    decision = decision.loc[px.index]
    tickers = list(px.columns)

    P = px.to_numpy(dtype=float)
    D = decision.to_numpy(dtype=float) == 1
    rebalance = px.index.isin(first_trading_days(px.index))

    shares = np.zeros(len(tickers))
    cash = float(capital)
    equity, cash_hist = [], []
    reb_dates, holdings, turnover, costs = [], [], [], []

    for i in range(len(px)):
        price = P[i]
        if rebalance[i]:
            value = cash + shares @ price
            new_shares = equal_weight_shares(value, price, shares, D[i], cost, sizing)
            traded = np.abs(new_shares - shares) @ price
            fee = traded * cost
            cash -= (new_shares - shares) @ price + fee
            shares = new_shares

            reb_dates.append(px.index[i])
            holdings.append(shares.copy())
            turnover.append(traded / value if value > 0 else 0.0)
            costs.append(fee)

        equity.append(cash + shares @ price)
        cash_hist.append(cash)

    reb_idx = pd.DatetimeIndex(reb_dates)
    return BacktestResult(
        equity=pd.Series(equity, index=px.index, name="equity"),
        cash=pd.Series(cash_hist, index=px.index, name="cash"),
        holdings=pd.DataFrame(holdings, index=reb_idx, columns=tickers),
        turnover=pd.Series(turnover, index=reb_idx, name="turnover"),
        costs=pd.Series(costs, index=reb_idx, name="costs"),
        capital=capital,
    )


def buy_and_hold(prices, start=None, end=None, capital=1_000_000, cost=0.001):
    """Equal weight buy and hold benchmark: buy all stocks equally on day one, never trade again."""
    px = prices.loc[start:end]
    first = px.iloc[0].to_numpy(dtype=float)
    n = px.shape[1]
    per_stock = capital / (1 + cost) / n  # leave room for the buy fee
    shares = per_stock / first
    cash = capital - shares @ first * (1 + cost)

    equity = px.to_numpy(dtype=float) @ shares + cash
    reb_idx = px.index[:1]
    return BacktestResult(
        equity=pd.Series(equity, index=px.index, name="equity"),
        cash=pd.Series(cash, index=px.index, name="cash"),
        holdings=pd.DataFrame([shares], index=reb_idx, columns=px.columns),
        turnover=pd.Series([1.0], index=reb_idx, name="turnover"),
        costs=pd.Series([shares @ first * cost], index=reb_idx, name="costs"),
        capital=capital,
    )


def equal_weight_rebalanced(prices, start=None, end=None, capital=1_000_000, cost=0.001):
    """Hold all 10 stocks, reset to equal weight every month (second benchmark)."""
    always = pd.DataFrame(1, index=prices.index, columns=prices.columns)
    return run_backtest(prices, always, start, end, capital, cost)
