# Money Matrix

Backtest of a MACD + EMA-200 pullback strategy on 10 US large caps, Jan 2018 to Dec 2024.

Made for the "Money Matrix" quant problem statement from the Finance & Economics Club (FEC), IIT Guwahati.
The task was to build a trading strategy, write a backtester with realistic rules, check it isn't overfit,
and compare it to an equal weight buy & hold benchmark.

## Strategy

Universe: AAPL, MSFT, NVDA, JPM, GS, CAT, XOM, PG, JNJ, PFE

- **Trend filter:** only hold stocks whose close is above their 200 day EMA
- **Buy:** MACD (12/26/9) crosses above its signal line *while MACD is still below zero* and price is above the EMA 200.
  The idea is to buy a stock in a long term uptrend right when a short term pullback ends.
- **Sell:** MACD crosses below its signal line while above zero and price is below the EMA 200
- **Risk rule:** never hold a stock while it closes below its EMA 200, even without a sell signal
- **Sizing:** split the portfolio equally between all stocks we want to hold, rebalance monthly

The parameters are the textbook defaults and were fixed before running anything.

## Backtest rules

- trades happen only at the close of the **first trading day of each month**
- the decision for that trade uses data up to the **previous close** (last day of the month before), so no look-ahead
- **10 bps** transaction cost on the value of every trade
- $1M starting capital, portfolio valued every day
- benchmark = equal weight **buy & hold** (buy all 10 on day one, never trade again)
- data is adjusted close from Yahoo Finance, saved in `data/` so results are reproducible. 2017 is only used to warm up the EMA.

## Results (2018-2024)

| | Strategy | Strategy, fixed 1/N sizing | Equal weight buy & hold | Equal weight, monthly rebalanced |
|---|---|---|---|---|
| Annualised return | 20.2% | 10.1% | 26.9% | 20.7% |
| Annualised volatility | 22.7% | 9.8% | 24.1% | 20.5% |
| Sharpe ratio (rf = 2%) | 0.84 | 0.83 | 1.03 | 0.92 |
| Max drawdown | -29.9% | -14.3% | -31.4% | -32.8% |
| Calmar ratio | 0.67 | 0.71 | 0.86 | 0.63 |
| Avg monthly turnover | 49.9% | 16.8% | 1.2% | 6.1% |
| Transaction costs paid | $84,139 | $19,736 | $999 | $9,046 |

![overview](results/overview.png)

**Short version:** the strategy made money in every test I ran, but it did **not** beat just buying all 10 stocks and holding them.
Buy & hold lets NVDA (up about 27x since 2018) grow into a huge part of the portfolio, while this strategy keeps cutting
every position back to equal weight each month. Its drawdown is only slightly smaller, because with the "split between picks"
sizing it is ~99% invested almost all the time: when only 1-2 stocks pass the filter, all the money goes into them.

The **fixed 1/N** version gives every stock at most 10% of the portfolio and leaves the rest in cash. That one actually
uses the trend filter to step out of the market (about 52% invested on average) and halves the max drawdown (-14.3% vs -31.4%)
at about the same Sharpe.

### Train / test split

Train is the first 5 years, test is the last 2 (as suggested in the problem statement). Nothing was tuned on the train period.

| | Train 2018-22 | Test 2023-24 |
|---|---|---|
| Strategy Sharpe | 0.89 | 0.71 |
| Strategy annual return | 23.4% | 13.0% |
| Fixed 1/N Sharpe | 0.78 | 1.03 |
| Buy & hold Sharpe | 0.63 | 2.02 |

The strategy got worse out of sample but stayed profitable. 2023 was the worst stretch: lots of whipsaws around the EMA
while the AI rally pushed buy & hold up.

### Overfitting checks (`robustness.py`)

- **Parameter sensitivity:** 20 nearby settings (EMA 150-250 x 4 MACD settings) give Sharpe between 0.67 and 0.95.
  The default (0.84) is in the middle of that range, not a lucky spike.
- **Walk-forward:** for each year 2021-2024, pick the EMA length with the best Sharpe on the previous 3 years and trade the next year with it.
  Sharpe 0.91 vs 0.83 for plain EMA 200, so re-tuning barely changes anything.
- **Costs:** going from 0 to 50 bps takes the annual return from 20.9% to 17.3%. Costs are not the reason it trails buy & hold.

![sensitivity](results/sensitivity.png)

## Changes from the first version

The first version was a single notebook (the one I submitted for the task). Going back over it I found and fixed:

1. **Results changed every run.** It downloaded data with `period="7y"`, so the window moved every day. Now the dates are fixed and the data is saved.
2. **Drawdowns inside a month were hidden.** Metrics were computed from one portfolio value per month, so e.g. the March 2020 crash looked smaller
   than it was. Everything is now computed from daily values.
3. **Cash went slightly negative.** The fee was charged on top of a fully invested portfolio. Sizing now solves for the fee first.
4. **The benchmark wasn't buy & hold.** It was rebalanced back to equal weight every month. Now there is a real buy & hold benchmark
   (the rebalanced one is kept as a second comparison).
5. **The methodology doc said the test period beat the train period on every metric.** It didn't (Sharpe 0.89 -> 0.71). Corrected in [docs/methodology.md](docs/methodology.md).
6. Replaced `pandas_ta` (unmaintained, breaks with numpy 2) with my own EMA/MACD, split the code into a package, added tests and the robustness checks.

How look-ahead bias is avoided: indicators at day t only use prices up to day t, and the backtester always trades on the
previous day's decision. `tests/test_signals.py` checks this directly: it computes the signals on the full data and on
data cut off at a few dates, and they have to match. If anything used future prices, cutting the data would change it.

## Limitations

- fractional shares, every order fills exactly at the close
- cash earns no interest, flat 2% risk free rate in the Sharpe ratio
- survivorship bias: these 10 stocks were picked because they are big companies *today*
- only 10 stocks and 7 years, so one stock (NVDA) can swing the whole comparison

## Running it

```
pip install -r requirements.txt
python run_backtest.py     # main results -> results/
python robustness.py       # sensitivity, walk-forward, costs
python -m pytest           # tests
```

`notebooks/analysis.ipynb` goes through the whole thing phase by phase with plots.
`download_data.py` re-downloads the data, but you don't need it because the csv files are in the repo.

## Layout

```
moneymatrix/
  data.py         load / download prices
  indicators.py   EMA, MACD
  signals.py      buy/sell/hold signals and 0/1 positions
  backtest.py     monthly backtester + benchmarks
  metrics.py      return, vol, Sharpe, drawdown, Calmar, ...
  plots.py
run_backtest.py   full period + train/test
robustness.py     parameter sensitivity, walk-forward, cost sensitivity
notebooks/        analysis notebook
tests/            pytest tests
data/             daily adjusted close and volume, 2017-2024
results/          tables (csv) and plots
docs/             methodology write-up
```

Team: Yash Choudhary, Chhavi Mittal
