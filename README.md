# Money Matrix

Backtest of a MACD + EMA-200 trend strategy on 10 US large caps, Jan 2018 to Dec 2024.

Made for the "Money Matrix" quant problem statement from the Finance & Economics Club (FEC), IIT Guwahati.
The task was to build a trading strategy, write a backtester with realistic rules, check it isn't overfit,
and compare it to an equal weight buy & hold benchmark.

## Strategy

Universe: AAPL, MSFT, NVDA, JPM, GS, CAT, XOM, PG, JNJ, PFE

- **Trend filter:** only hold stocks whose close is above their 200 day EMA
- **Buy:** MACD (12/26/9) crosses above its signal line while price is above the EMA 200
- **Sell:** price closes below the EMA 200
- **Sizing:** split the portfolio equally between all stocks we want to hold, rebalance monthly

This is "v2". The original rules from the problem statement only bought when the MACD cross happened
**below zero** (the end of a pullback) and had a stricter sell rule. They are still in the code
(`all_targets(prices, rules="original")`) and in every results table, see [why I changed them](#why-v2) below.

MACD 12/26/9 and EMA 200 are the textbook defaults, not tuned.

## Backtest rules

- trades happen only at the close of the **first trading day of each month**
- the decision for that trade uses data up to the **previous close** (last day of the month before), so no look-ahead
- **10 bps** transaction cost on the value of every trade
- $1M starting capital, portfolio valued every day
- benchmark = equal weight **buy & hold** (buy all 10 on day one, never trade again)
- data is adjusted close from Yahoo Finance, saved in `data/` so results are reproducible. 2017 is only used to warm up the EMA.

## Results (2018-2024)

| | Strategy (v2) | Original rules | Equal weight buy & hold | Equal weight, monthly rebalanced |
|---|---|---|---|---|
| Annualised return | **26.7%** | 20.2% | 26.9% | 20.7% |
| Annualised volatility | 23.1% | 22.7% | 24.1% | 20.5% |
| Sharpe ratio (rf = 2%) | **1.06** | 0.84 | 1.03 | 0.92 |
| Max drawdown | -30.0% | -29.9% | -31.4% | -32.8% |
| Calmar ratio | **0.89** | 0.67 | 0.86 | 0.63 |
| Avg monthly turnover | 48.8% | 49.9% | 1.2% | 6.1% |
| Transaction costs paid | $98,589 | $84,139 | $999 | $9,046 |

Return by year (`results/yearly_returns.csv`):

| | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|
| Strategy (v2) | **+2.4%** | +39.9% | **+57.4%** | +48.1% | **+0.5%** | +10.6% | +41.3% |
| Original rules | +4.4% | +33.1% | +43.8% | +42.0% | +0.6% | **-9.6%** | +40.0% |
| Buy & hold | -7.1% | +37.1% | +32.1% | +50.6% | -18.9% | +51.0% | +70.6% |

![overview](results/overview.png)

**Short version:** over the whole period v2 matches buy & hold on return (26.7% vs 26.9% a year) with a slightly better
Sharpe and drawdown (with 10 stocks and 7 years that small difference is within noise), and it clearly beats the
monthly rebalanced equal weight portfolio. It earns that in bad years: it was
flat in 2018 and 2022 while buy & hold lost 7% and 19%. It still **lags buy & hold in strong bull markets** like 2023-24,
because buy & hold lets NVDA (up about 27x since 2018) grow into a huge part of the portfolio while this strategy cuts
every position back to equal weight each month.

### Why v2

The original rules trailed buy & hold by almost 7% a year, and most of that was 2023 (-9.6% vs +51%). Looking at the holdings:

- In 2023 NVDA closed above its EMA 200 on 97% of days and AAPL/MSFT on 88%, but none of them were held until September-November.
- The reason is the buy rule. Once a stock is sold, it can only come back after a MACD cross **below zero**. In a strong uptrend
  MACD stays above zero, so that never happens.
- Meanwhile all the money sat in whatever 1-2 stocks did have a signal (50/50 GS and XOM for most of early 2023).

So v2 drops the "below zero" condition and just exits when the trend breaks. I found this problem by looking at 2023, so
2023-24 is **not a fully blind test** for v2. To limit that, I compared v2 with a few other simple ideas on 2018-2022 only
and would have kept whichever was best there (it was v2):

| version (2018-2022 only) | Sharpe | Max drawdown |
|---|---|---|
| original rules | 0.89 | -29.9% |
| **v2** | **1.01** | -30.0% |
| only the EMA 200 filter, no MACD | 0.81 | -30.0% |
| top 5 by 6 month momentum, above EMA 200 | 0.83 | -24.1% |
| top 5 by 12 month momentum, above EMA 200 | 0.70 | -23.5% |
| v2, but don't trim winners each month | 0.74 | -21.8% |

### Train / test split

Train is the first 5 years, test is the last 2 (as suggested in the problem statement).

| | Train 2018-22 | Test 2023-24 |
|---|---|---|
| v2 Sharpe | 1.01 | **1.34** |
| v2 annual return | 27.5% | 25.9% |
| Original rules Sharpe | 0.89 | 0.71 |
| Original rules annual return | 23.4% | 13.0% |
| Buy & hold Sharpe | 0.63 | 2.02 |

v2 was the best variant on the train years, but the idea for it came from looking at 2023, so the test numbers are
more optimistic than a truly blind test would be. It still trails buy & hold over 2023-24 (48.7% a year).

### Overfitting checks (`robustness.py`)

- **Parameter sensitivity:** 20 nearby settings (EMA 150-250 x 4 MACD settings) give Sharpe between 0.84 and 1.07 (median 1.01).
  The default (1.06) is not a lucky spike.
- **Walk-forward:** for each year 2021-2024, pick the EMA length with the best Sharpe on the previous 3 years and trade the next year with it.
  That gives Sharpe 0.85 vs 1.16 for just keeping EMA 200 (it picked EMA 175 for 2022 and got hit harder), so re-tuning doesn't help.
- **Costs:** going from 0 to 50 bps takes the annual return from 27.5% to 23.8%.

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
7. **v2 rules** (see [Why v2](#why-v2)): the original buy rule kept the strategy out of the market's strongest stocks for most of 2023.

How look-ahead bias is avoided: indicators at day t only use prices up to day t, and the backtester always trades on the
previous day's decision. `tests/test_signals.py` checks this directly: it computes the signals on the full data and on
data cut off at a few dates, and they have to match. If anything used future prices, cutting the data would change it.

## Limitations

- fractional shares, every order fills exactly at the close
- cash earns no interest, flat 2% risk free rate in the Sharpe ratio
- survivorship bias: these 10 stocks were picked because they are big companies *today*
- only 10 stocks and 7 years, so one stock (NVDA) can swing the whole comparison
- when only 1-2 stocks pass the filter the whole portfolio goes into them, so the drawdown is about the same as buy & hold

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
  signals.py      buy/sell/hold signals and 0/1 positions (v2 and original rules)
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
