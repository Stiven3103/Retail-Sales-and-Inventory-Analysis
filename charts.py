"""Matplotlib charts: monthly revenue and top products."""
import os
import matplotlib.pyplot as plt


def _finish(fig, path, show):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    if show:
        plt.show()
    plt.close(fig)
    return path


def monthly_revenue_chart(monthly, path="outputs/monthly_revenue.png", show=True):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.bar(monthly["month"], monthly["revenue"], color="#4C78A8")
    ax.bar_label(bars, fmt="%.0f", fontsize=8)
    ax.set(title="Monthly Revenue", xlabel="Month", ylabel="Revenue (Rs.)")
    ax.tick_params(axis="x", rotation=45)
    return _finish(fig, path, show)


def top_products_chart(top, path="outputs/top_products.png", show=True):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ordered = top.iloc[::-1]
    bars = ax.barh(ordered["name"], ordered["revenue"], color="#F58518")
    ax.bar_label(bars, fmt="%.0f", fontsize=8)
    ax.set(title="Top Products by Revenue", xlabel="Revenue (Rs.)")
    return _finish(fig, path, show)
