# Methodology

Yash Choudhary, Chhavi Mittal. FEC Quant task (Money Matrix), IIT Guwahati.

This replaces the original Word document. The text is mostly the same, but the numbers are from the fixed
backtest (2018-2024, daily mark to market) and the robustness section is corrected.

## 1. Alpha hypothesis

The strategy combines two indicators, EMA-200 and MACD. The core idea is simple: if a stock is in a long term
uptrend but has had a short term dip and is now recovering, that is a good entry point.

EMA-200 is the trend filter. Price above the EMA-200 means the stock is in a bullish regime. It is widely followed,
so buyers tend to step in near it.

The MACD crossover from below zero confirms the short term recovery. Requiring MACD to be below zero at the cross
means we are not chasing an overbought move, we are entering after a real pullback. Both trend and momentum are
aligned at entry.

The sell signal is the mirror: MACD crosses down from above zero while price is already below the EMA-200, so both
trend and momentum have turned negative. On top of that, we never hold a stock that closes below its EMA-200.

## 2. Parameter choices

**EMA-200:** standard long term trend indicator. Shorter periods (50, 100) flip too often because every small
correction pushes the price below them. 200 is slow enough to mean something.

**MACD 12/26/9:** the default settings (Gerald Appel) for daily data. Kept unchanged on purpose. Changing them
without a reason would just be fitting this dataset.

**Monthly rebalancing:** required by the problem statement. It also makes sense here because a pullback-and-recover
setup plays out over weeks, not days, and trading less keeps costs down.

**Equal weight sizing:** the portfolio is split equally between all stocks with an active buy. Simpler than
mean-variance optimisation and adds no extra parameters. A fixed 1/N version (max 10% per stock, rest in cash) is
also reported, because the split version ends up almost fully invested in whatever few stocks pass the filter.

**10 bps transaction cost:** given in the problem statement. Probably conservative for these very liquid stocks.

## 3. Robustness conclusion

Train = 2018-2022, test = 2023-2024.

| | Train | Test |
|---|---|---|
| Sharpe | 0.89 | 0.71 |
| Annual return | 23.4% | 13.0% |
| Max drawdown | -29.9% | -21.6% |

The test period is **worse** than train, but the strategy is still profitable on data it never saw. (The original
version of this document said the test period was better on every metric. That was wrong.)

Why we still think it is not overfit:

- **No parameters were optimised.** EMA-200 and MACD 12/26/9 are textbook defaults chosen before any backtest.
- **Parameter sensitivity:** 20 nearby settings (EMA 150-250, MACD 8/17/9 to 14/30/9) all give a Sharpe between
  0.67 and 0.95. The default sits in the middle. An overfit strategy would have a sharp peak at the chosen values.
- **Walk-forward:** re-choosing the EMA length every year from the previous 3 years gives a Sharpe of 0.91 over
  2021-2024 vs 0.83 for the fixed EMA-200, so tuning adds very little.
- **The period covers several regimes:** the 2018 Q4 sell-off, the 2020 COVID crash, the 2022 rate hike bear market
  and the 2023-24 AI rally.

## 4. Against the benchmark

Over the full period the strategy returned 20.2% a year (Sharpe 0.84, max drawdown -29.9%), while equal weight
buy & hold returned 26.9% (Sharpe 1.03, max drawdown -31.4%). So the strategy did **not** beat the benchmark.

The main reason is NVDA: it went up about 27x over the period, and buy & hold lets it grow into a large share of the
portfolio, while the strategy keeps cutting positions back to equal weight every month. The strategy did hold up
better in 2022, when the trend filter moved it out of the stocks that were falling.

With fixed 1/N sizing the strategy returned 10.1% a year with a max drawdown of only -14.3% and a similar Sharpe
(0.83). That fits the original goal better: lower risk for a reasonable return.
