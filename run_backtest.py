"""Main results: full period backtest, benchmarks and the train/test split.

python run_backtest.py
"""
from pathlib import Path

import matplotlib
import pandas as pd

from moneymatrix import (BACKTEST_END, BACKTEST_START, all_targets, buy_and_hold,
                         equal_weight_rebalanced, load_prices, run_backtest, summary_table)
from moneymatrix.metrics import format_table, yearly_returns
from moneymatrix.plots import overview

RESULTS = Path(__file__).resolve().parent / "results"

# train = first 5 years, test = last 2 years (as suggested in the problem statement)
TRAIN = ("2018-01-01", "2022-12-31")
TEST = ("2023-01-01", "2024-12-31")


def main():
    RESULTS.mkdir(exist_ok=True)
    prices = load_prices()
    targets = all_targets(prices)  # v2 rules, MACD 12/26/9 + EMA 200
    original = all_targets(prices, rules="original")  # rules from the problem statement

    full = {
        "Strategy": run_backtest(prices, targets, BACKTEST_START, BACKTEST_END),
        "Original rules": run_backtest(prices, original, BACKTEST_START, BACKTEST_END),
        "Equal weight buy & hold": buy_and_hold(prices, BACKTEST_START, BACKTEST_END),
        "Equal weight (monthly rebalanced)": equal_weight_rebalanced(prices, BACKTEST_START,
                                                                     BACKTEST_END),
    }
    table = summary_table(full)
    table.to_csv(RESULTS / "full_period.csv")
    print(f"\nFull period {BACKTEST_START} to {BACKTEST_END}")
    print(format_table(table).to_string())

    split = {
        "Strategy train": run_backtest(prices, targets, *TRAIN),
        "Strategy test": run_backtest(prices, targets, *TEST),
        "Original train": run_backtest(prices, original, *TRAIN),
        "Original test": run_backtest(prices, original, *TEST),
        "Buy & hold train": buy_and_hold(prices, *TRAIN),
        "Buy & hold test": buy_and_hold(prices, *TEST),
    }
    split_table = summary_table(split)
    split_table.to_csv(RESULTS / "train_test.csv")
    print(f"\nTrain {TRAIN[0]}..{TRAIN[1]}  vs  test {TEST[0]}..{TEST[1]}")
    print(format_table(split_table).to_string())

    # the plot only shows the strategy and the benchmark the problem statement asks for
    yearly = pd.DataFrame({name: yearly_returns(res) for name, res in full.items()})
    yearly.to_csv(RESULTS / "yearly_returns.csv")
    print("\nReturn by calendar year")
    print((yearly * 100).round(1).to_string())

    shown = {k: full[k] for k in ["Strategy", "Original rules", "Equal weight buy & hold"]}
    overview(shown, path=RESULTS / "overview.png")

    full["Strategy"].turnover.to_csv(RESULTS / "monthly_turnover.csv")
    print(f"\nsaved tables and plots to {RESULTS}")


if __name__ == "__main__":
    matplotlib.use("Agg")  # only saving figures, no window needed
    pd.set_option("display.width", 200)
    main()
