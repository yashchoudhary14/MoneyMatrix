"""Overfitting checks (phase 4 of the problem statement).

1. parameter sensitivity: does it fall apart if the EMA / MACD lengths change a bit?
2. walk-forward: pick the EMA length on the previous 3 years, trade the next year
3. transaction cost sensitivity

python robustness.py
"""
from pathlib import Path

import matplotlib
import pandas as pd

from moneymatrix import (BACKTEST_END, BACKTEST_START, all_targets, buy_and_hold,
                         load_prices, run_backtest, summary, summary_table)
from moneymatrix.backtest import BacktestResult
from moneymatrix.metrics import daily_returns, format_table, sharpe
from moneymatrix.plots import sensitivity_heatmap

RESULTS = Path(__file__).resolve().parent / "results"

EMA_GRID = [150, 175, 200, 225, 250]
MACD_GRID = [(8, 17, 9), (10, 22, 9), (12, 26, 9), (14, 30, 9)]

_cache = {}


def targets_for(prices, ema_len=200, macd=(12, 26, 9)):
    key = (ema_len, macd)
    if key not in _cache:
        fast, slow, sig = macd
        _cache[key] = all_targets(prices, ema_len=ema_len, fast=fast, slow=slow, signal=sig)
    return _cache[key]


def parameter_sensitivity(prices):
    rows = []
    for ema_len in EMA_GRID:
        for m in MACD_GRID:
            res = run_backtest(prices, targets_for(prices, ema_len, m), BACKTEST_START, BACKTEST_END)
            s = summary(res)
            rows.append({"EMA": ema_len, "MACD": "/".join(map(str, m)),
                         "Sharpe": s["Sharpe ratio"], "CAGR": s["Annualised return"],
                         "MaxDD": s["Max drawdown"]})
    return pd.DataFrame(rows)


def _chain(pieces, capital):
    """Glue yearly backtests together into one result."""
    return BacktestResult(
        equity=pd.concat([p.equity for p in pieces]),
        cash=pd.concat([p.cash for p in pieces]),
        holdings=pd.concat([p.holdings for p in pieces]),
        turnover=pd.concat([p.turnover for p in pieces]),
        costs=pd.concat([p.costs for p in pieces]),
        capital=capital,
    )


def walk_forward(prices, test_years=range(2021, 2025), train_len=3, capital=1_000_000):
    """Each year: choose the EMA length with the best Sharpe on the previous
    `train_len` years, then trade the next year with it. Only the test years
    are stitched together, so every number here is out of sample.

    (each year starts from cash, so there is a small extra cost at every year boundary)
    """
    log, pieces, fixed_pieces = [], [], []
    cap = fixed_cap = capital
    for year in test_years:
        train = (f"{year - train_len}-01-01", f"{year - 1}-12-31")
        test = (f"{year}-01-01", f"{year}-12-31")

        scores = {}
        for ema_len in EMA_GRID:
            res = run_backtest(prices, targets_for(prices, ema_len), *train)
            scores[ema_len] = sharpe(daily_returns(res.equity, res.capital))
        best = max(scores, key=scores.get)

        res = run_backtest(prices, targets_for(prices, best), *test, capital=cap)
        fixed = run_backtest(prices, targets_for(prices, 200), *test, capital=fixed_cap)
        pieces.append(res)
        fixed_pieces.append(fixed)
        cap = res.equity.iloc[-1]
        fixed_cap = fixed.equity.iloc[-1]

        log.append({"test year": year, "train": f"{train[0][:4]}-{train[1][:4]}",
                    "chosen EMA": best, "train Sharpe": scores[best],
                    "test return": res.equity.iloc[-1] / res.capital - 1,
                    "EMA 200 test return": fixed.equity.iloc[-1] / fixed.capital - 1})

    start = f"{test_years[0]}-01-01"
    compare = {
        "Walk-forward": _chain(pieces, capital),
        "Fixed EMA 200": _chain(fixed_pieces, capital),
        "Buy & hold": buy_and_hold(prices, start, BACKTEST_END),
    }
    return pd.DataFrame(log), summary_table(compare)


def cost_sensitivity(prices):
    targets = targets_for(prices)
    out = {}
    for bps in [0, 5, 10, 20, 50]:
        res = run_backtest(prices, targets, BACKTEST_START, BACKTEST_END, cost=bps / 10_000)
        out[f"{bps} bps"] = res
    return summary_table(out)


def main():
    RESULTS.mkdir(exist_ok=True)
    prices = load_prices()

    sens = parameter_sensitivity(prices)
    sens.to_csv(RESULTS / "sensitivity.csv", index=False)
    grid = sens.pivot(index="EMA", columns="MACD", values="Sharpe")
    grid = grid[["/".join(map(str, m)) for m in MACD_GRID]]
    print("\nSharpe ratio for nearby parameters (default is EMA 200, MACD 12/26/9)")
    print(grid.round(2).to_string())
    print(f"range: {sens.Sharpe.min():.2f} to {sens.Sharpe.max():.2f}, "
          f"median {sens.Sharpe.median():.2f}")
    sensitivity_heatmap(grid, path=RESULTS / "sensitivity.png")

    log, wf = walk_forward(prices)
    log.to_csv(RESULTS / "walk_forward_log.csv", index=False)
    wf.to_csv(RESULTS / "walk_forward.csv")
    print("\nWalk-forward (train 3 years -> test next year)")
    print(log.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    print(format_table(wf).to_string())

    costs = cost_sensitivity(prices)
    costs.to_csv(RESULTS / "cost_sensitivity.csv")
    print("\nTransaction cost sensitivity")
    print(format_table(costs).loc[["Annualised return", "Sharpe ratio", "Total costs paid"]].to_string())


if __name__ == "__main__":
    matplotlib.use("Agg")  # only saving figures, no window needed
    pd.set_option("display.width", 200)
    main()
