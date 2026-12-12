# Methodology

Yash Choudhary, Chhavi Mittal. FEC Quant task (Money Matrix), IIT Guwahati.

This replaces the original Word document. The numbers are from the fixed backtest (2018-2024, daily mark to
market). Section 5 explains the v2 rules, which came after the original submission.

## 1. Alpha hypothesis

The strategy combines two indicators, EMA-200 and MACD. The idea: only own a stock while it is in a long term
uptrend, and use short term momentum to time the entry.

EMA-200 is the trend filter. Price above the EMA-200 means the stock is in a bullish regime. It is widely followed,
so buyers tend to step in near it, and a close below it is a simple, objective sign that the trend is over.

A MACD cross above its signal line means short term momentum has turned up, so we are not buying while the stock is
still falling. Both trend and momentum are aligned at entry.

- **Buy:** MACD crosses above its signal line and price is above the EMA-200
- **Sell:** price closes below the EMA-200

The original rules (from the problem statement) also required MACD to be below zero at the buy cross, i.e. only buy
right after a pullback, and sold on a MACD cross from above zero with price below the EMA. Section 5 explains why
that was dropped.

## 2. Parameter choices

**EMA-200:** standard long term trend indicator. Shorter periods (50, 100) flip too often because every small
correction pushes the price below them. 200 is slow enough to mean something.

**MACD 12/26/9:** the default settings (Gerald Appel) for daily data. Kept unchanged on purpose. Changing them
without a reason would just be fitting this dataset.

**Monthly rebalancing:** required by the problem statement. Trend moves play out over weeks or months, not days,
and trading less keeps costs down.

**Equal weight sizing:** the portfolio is split equally between all stocks with an active buy. Simpler than
mean-variance optimisation and adds no extra parameters.

**10 bps transaction cost:** given in the problem statement. Probably conservative for these very liquid stocks.

## 3. Robustness conclusion

Train = 2018-2022, test = 2023-2024. The v2 rules were picked by comparing a few simple variants on the train
years only (section 5), but the problem they fix was found by looking at 2023. So the test years are not fully
unseen for v2, and its test numbers should be read as optimistic.

| | v2 train | v2 test | original train | original test |
|---|---|---|---|---|
| Sharpe | 1.01 | 1.34 | 0.89 | 0.71 |
| Annual return | 27.5% | 25.9% | 23.4% | 13.0% |
| Max drawdown | -30.0% | -16.7% | -29.9% | -21.6% |

The original rules got clearly worse out of sample. v2 holds up, with the caveat above. (The first version of this
document said the test period was better on every metric. That was wrong.)

Why we think it is not overfit:

- **The indicator parameters were never optimised.** EMA-200 and MACD 12/26/9 are textbook defaults.
- **Parameter sensitivity:** 20 nearby settings (EMA 150-250, MACD 8/17/9 to 14/30/9) all give a Sharpe between
  0.84 and 1.07 (median 1.01). An overfit strategy would have a sharp peak at the chosen values.
- **Walk-forward:** re-choosing the EMA length every year from the previous 3 years gives a Sharpe of 0.85 over
  2021-2024 vs 1.16 for the fixed EMA-200, so tuning the parameter does not help.
- **The period covers several regimes:** the 2018 Q4 sell-off, the 2020 COVID crash, the 2022 rate hike bear market
  and the 2023-24 AI rally.

## 4. Against the benchmark

Over the full period v2 returned 26.7% a year (Sharpe 1.06, max drawdown -30.0%), and equal weight buy & hold
returned 26.9% (Sharpe 1.03, max drawdown -31.4%). So it roughly matches the benchmark with slightly better risk
numbers, and beats the monthly rebalanced equal weight portfolio (20.7%, Sharpe 0.92).

It wins in down years (2018: +2.4% vs -7.1%, 2022: +0.5% vs -18.9%) because the trend filter moves it out of falling
stocks. It loses in strong bull years (2023-24: 25.9% vs 48.7% a year) because buy & hold lets NVDA, up about 27x over
the period, grow into a large share of the portfolio, while the strategy keeps cutting positions back to equal weight.

## 5. Why the rules changed (v2)

With the original rules the strategy returned 20.2% a year (Sharpe 0.84), and 2023 alone was -9.6% vs +51% for buy & hold.
In 2023 NVDA closed above its EMA-200 on 97% of days and AAPL/MSFT on 88%, but none of them were held until
September-November. Once a stock was sold, it could only be bought again after a MACD cross below zero, and in a strong
uptrend MACD stays above zero. The money sat in the 1-2 stocks that did have a signal instead.

Variants compared on 2018-2022 only:

| version | Sharpe | Max drawdown |
|---|---|---|
| original rules | 0.89 | -29.9% |
| **v2: any MACD cross above the EMA, exit below the EMA** | **1.01** | -30.0% |
| EMA-200 filter only, no MACD | 0.81 | -30.0% |
| top 5 by 6 month momentum, above EMA-200 | 0.83 | -24.1% |
| top 5 by 12 month momentum, above EMA-200 | 0.70 | -23.5% |
| v2 without trimming winners each month | 0.74 | -21.8% |

v2 was best on the train years and is also the smallest change to the original idea, so that is what we kept.
With 10 stocks and 7 years, differences of 0.1-0.2 in Sharpe are within noise, so none of this proves an edge.
