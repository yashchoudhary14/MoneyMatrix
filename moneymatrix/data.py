"""Loading (and re-downloading) the daily price data.

The csv files in data/ were downloaded once with download_data.py and committed,
so every run of the backtest uses exactly the same numbers. Before this the
notebook used yfinance's period="7y", which meant the results changed depending
on the day you ran it.
"""
from pathlib import Path

import pandas as pd

# the 10 stocks given in the problem statement
TICKERS = ["AAPL", "MSFT", "NVDA", "JPM", "GS", "CAT", "XOM", "PG", "JNJ", "PFE"]

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# 2017 is only there so the 200 day EMA is warmed up by Jan 2018.
# the backtest itself runs 2018-01-01 to 2024-12-31
DOWNLOAD_START = "2017-01-01"
DOWNLOAD_END = "2025-01-01"  # yfinance treats end as exclusive

BACKTEST_START = "2018-01-01"
BACKTEST_END = "2024-12-31"


def download(tickers=TICKERS, start=DOWNLOAD_START, end=DOWNLOAD_END):
    """Download daily adjusted close and volume from Yahoo Finance."""
    import yfinance as yf  # only needed when refreshing the csv files

    # auto_adjust=True gives split/dividend adjusted prices in the "Close" column,
    # which is the adjusted close the problem statement asks for
    raw = yf.download(tickers, start=start, end=end, auto_adjust=True, progress=False)
    prices = clean(raw["Close"][tickers])
    volume = clean(raw["Volume"][tickers])
    return prices, volume


def clean(df):
    """Sort, drop duplicate dates and fill small gaps.

    Only forward fill is used (carry the last known value forward). Back filling
    would copy a future price into the past, which is a sneaky form of look-ahead.
    """
    df = df.sort_index()
    df = df[~df.index.duplicated(keep="first")]
    df = df.ffill()
    return df.dropna()  # rows at the very start where some ticker has no data yet


def save(prices, volume, data_dir=DATA_DIR):
    data_dir.mkdir(exist_ok=True)
    prices.to_csv(data_dir / "prices.csv", float_format="%.6f")
    volume.to_csv(data_dir / "volume.csv", float_format="%.0f")


def load_prices(data_dir=DATA_DIR):
    return _load(data_dir / "prices.csv")


def load_volume(data_dir=DATA_DIR):
    return _load(data_dir / "volume.csv")


def _load(path):
    if not path.exists():
        raise FileNotFoundError(f"{path} not found, run `python download_data.py` first")
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    df.index.name = "Date"
    return df
