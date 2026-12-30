"""Part D - build the six charts from the CSV files exported from Hive.
Name: VINOD VINCENT   Roll No: 2026EMAI10072
Tool: Python 3 + pandas + matplotlib. The raw dataset is never read here.
Run:  python viz/make_charts.py        (reads ../outputs, writes viz/charts/*.png)
"""
# %% imports and style
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

try:
    ROOT = Path(__file__).resolve().parent.parent
except NameError:                      # running inside a notebook
    ROOT = Path.cwd().parent
OUT, CH = ROOT / "outputs", ROOT / "viz" / "charts"
CH.mkdir(parents=True, exist_ok=True)
BLUE, ORANGE, GREY, LIGHT = "#1F4E79", "#D9822B", "#6B6B6B", "#9DB7D5"   # distinct in greyscale too
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "figure.dpi": 150, "savefig.bbox": "tight"})
lakh = FuncFormatter(lambda v, _: f"{v/1e5:,.0f}")
PERIOD = "Jan 2024 - Dec 2025"
rd = lambda name: pd.read_csv(OUT / name)

# %% V1 monthly revenue trend (C5)
d = rd("C5_monthly_revenue.csv")
fig, ax = plt.subplots(figsize=(9, 4.2))
ax.plot(d.year_month, d.revenue_inr, color=BLUE, marker="o", lw=2)
pk = d.revenue_inr.idxmax()
ax.annotate(f"Peak {d.year_month[pk]}\nINR {d.revenue_inr[pk]/1e5:,.1f} lakh", (pk, d.revenue_inr[pk]),
            textcoords="offset points", xytext=(-95, -38), color=ORANGE, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=ORANGE))
ax.set_title(f"Monthly revenue (Completed orders), {PERIOD}")
ax.set_xlabel("Month (yyyy-MM)"); ax.set_ylabel("Revenue (INR lakh)")
ax.yaxis.set_major_formatter(lakh); ax.set_xticks(range(len(d))); ax.set_xticklabels(d.year_month, rotation=60, ha="right")
ax.grid(axis="y", alpha=.3); fig.savefig(CH / "V1_monthly_revenue.png"); plt.close(fig)

# %% V2 revenue by category (C3)
d = rd("C3_category_revenue.csv").sort_values("revenue_inr")
fig, ax = plt.subplots(figsize=(8, 4.2))
bars = ax.barh(d.product_category, d.revenue_inr, color=BLUE)
for b, p in zip(bars, d.pct_of_revenue):
    ax.text(b.get_width(), b.get_y() + b.get_height()/2, f"  {p:.1f}%", va="center", fontsize=9)
ax.set_title(f"Revenue by product category (Completed orders), {PERIOD}")
ax.set_xlabel("Revenue (INR lakh)"); ax.set_ylabel("Product category")
ax.xaxis.set_major_formatter(lakh); ax.set_xlim(0, d.revenue_inr.max() * 1.15)
fig.savefig(CH / "V2_category_revenue.png"); plt.close(fig)

# %% V3 revenue by city (C6)
d = rd("C6_city_revenue.csv").sort_values("revenue_inr")
fig, ax = plt.subplots(figsize=(8, 5.2))
ax.barh(d.city, d.revenue_inr, color=BLUE)
ax.set_title(f"Revenue by city (Completed orders, 14 cities), {PERIOD}")
ax.set_xlabel("Revenue (INR lakh)"); ax.set_ylabel("City")
ax.xaxis.set_major_formatter(lakh); fig.savefig(CH / "V3_city_revenue.png"); plt.close(fig)

# %% V4 payment method distribution (C8) - donut, 6 slices
d = rd("C8_payment_methods.csv")
fig, ax = plt.subplots(figsize=(6.2, 4.6))
cols = ["#1F4E79", "#D9822B", "#5B8DB8", "#B5651D", "#9DB7D5", "#6B6B6B"]
lab = [f"{n}\n{p:.1f}%" for n, p in zip(d.payment_method, d.pct_of_orders)]
ax.pie(d.orders, labels=lab, startangle=60, counterclock=False, labeldistance=1.12,
       colors=cols[:len(d)], wedgeprops=dict(width=.42, edgecolor="white"), textprops={"fontsize": 9})
ax.set_title(f"Share of orders by payment method (all orders), {PERIOD}")
fig.savefig(CH / "V4_payment_methods.png"); plt.close(fig)

# %% V5 order status distribution (C2b)
d = rd("C2_status_split.csv")
fig, ax = plt.subplots(figsize=(6.5, 4))
bars = ax.bar(d.order_status, d.orders, color=[BLUE, ORANGE, GREY][:len(d)])
for b, p in zip(bars, d.pct_of_orders):
    ax.text(b.get_x() + b.get_width()/2, b.get_height(), f"{b.get_height():,.0f}\n({p:.1f}%)", ha="center", va="bottom", fontsize=9)
ax.set_title(f"Orders by final status, {PERIOD}")
ax.set_xlabel("Order status"); ax.set_ylabel("Number of orders")
ax.set_ylim(0, d.orders.max() * 1.18); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
fig.savefig(CH / "V5_order_status.png"); plt.close(fig)

# %% V6 return rate by category (C10) vs overall return rate (C9)
d = rd("C10_category_return_rate.csv").sort_values("return_rate_pct")
overall = rd("C9_cancel_return_pct.csv").returned_pct[0]
fig, ax = plt.subplots(figsize=(8, 4.4))
ax.barh(d.product_category, d.return_rate_pct, color=[ORANGE if v > overall else LIGHT for v in d.return_rate_pct], label="Category return rate")
ax.axvline(overall, color=GREY, ls="--", lw=1.5, label=f"Overall return rate {overall:.1f}%")
for y, v in enumerate(d.return_rate_pct):
    ax.text(v, y, f"  {v:.1f}%", va="center", fontsize=9)
ax.set_title(f"Return rate by product category, {PERIOD}")
ax.set_xlabel("Returned orders as % of all orders"); ax.set_ylabel("Product category")
ax.set_xlim(0, d.return_rate_pct.max() * 1.15); ax.legend(loc="lower right", frameon=False)
fig.savefig(CH / "V6_return_rate_by_category.png"); plt.close(fig)
print("Charts written to", CH)
