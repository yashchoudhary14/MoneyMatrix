"""Re-download the price/volume data into data/.

You don't need to run this, the csv files are already in the repo.
It's only here to show where the data came from (and to refresh it).
"""
from moneymatrix import data

if __name__ == "__main__":
    prices, volume = data.download()
    print(prices.head())
    print(f"{len(prices)} trading days, {prices.index[0].date()} to {prices.index[-1].date()}")
    print("missing values:", int(prices.isna().sum().sum()))
    data.save(prices, volume)
    print("saved to", data.DATA_DIR)
