"""The plots asked for in the problem statement (+ a couple of extra ones)."""
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

from .metrics import daily_returns, drawdown, rolling_sharpe

COLORS = {"Strategy": "tab:green", "Equal weight buy & hold": "tab:gray",
          "Equal weight (monthly rebalanced)": "tab:blue", "Original rules": "tab:orange"}


def _color(name):
    return COLORS.get(name)


def overview(results, strategy="Strategy", path=None):
    """4 panels: equity curve (log), drawdown, rolling 6m Sharpe, monthly turnover."""
    fig, ax = plt.subplots(4, 1, figsize=(12, 15))

    for name, res in results.items():
        style = "-" if name == strategy else "--"
        ax[0].plot(res.equity, style, label=name, color=_color(name), lw=1.3)
    ax[0].set_yscale("log")
    ax[0].set_title("Equity curve (log scale), $1M start")
    ax[0].set_ylabel("Portfolio value ($)")
    # log axis puts 2M, 3M... on minor ticks. skip the ones under $1M, they overlap
    millions = mtick.FuncFormatter(lambda v, _: f"${round(v / 1e6, 1):g}M" if v >= 0.95e6 else "")
    ax[0].yaxis.set_major_formatter(millions)
    ax[0].yaxis.set_minor_formatter(millions)
    ax[0].legend()

    for name, res in results.items():
        dd = drawdown(res.equity, res.capital)
        if name == strategy:
            ax[1].fill_between(dd.index, dd, 0, color="tab:red", alpha=0.35, label=name)
        else:
            ax[1].plot(dd, "--", color=_color(name), lw=1, label=name)
    ax[1].set_title("Drawdown")
    ax[1].yaxis.set_major_formatter(mtick.PercentFormatter(1.0))
    ax[1].legend(loc="lower left")

    for name, res in results.items():
        rs = rolling_sharpe(daily_returns(res.equity, res.capital))
        ax[2].plot(rs, "-" if name == strategy else "--", color=_color(name), lw=1.1, label=name)
    ax[2].axhline(0, color="black", lw=0.8)
    ax[2].axhline(1, color="tab:green", lw=0.8, ls=":")
    ax[2].set_title("Rolling 6 month Sharpe ratio (126 trading days)")
    ax[2].legend(loc="lower left")

    to = results[strategy].turnover
    ax[3].bar(to.index, to.values, width=20, color="steelblue")
    ax[3].set_title(f"Monthly turnover ({strategy})")
    ax[3].yaxis.set_major_formatter(mtick.PercentFormatter(1.0))

    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=110)
    return fig


def sensitivity_heatmap(table, value="Sharpe ratio", path=None):
    """table: DataFrame indexed by EMA length, columns = MACD setting."""
    fig, ax = plt.subplots(figsize=(7, 4.5))
    im = ax.imshow(table.values, cmap="RdYlGn", aspect="auto")
    ax.set_xticks(range(table.shape[1]), table.columns)
    ax.set_yticks(range(table.shape[0]), table.index)
    ax.set_xlabel("MACD (fast, slow, signal)")
    ax.set_ylabel("EMA length")
    for i in range(table.shape[0]):
        for j in range(table.shape[1]):
            ax.text(j, i, f"{table.values[i, j]:.2f}", ha="center", va="center", fontsize=9)
    ax.set_title(f"{value} for nearby parameters (2018-2024)")
    fig.colorbar(im, ax=ax)
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=110)
    return fig
