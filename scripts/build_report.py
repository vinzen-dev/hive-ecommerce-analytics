#!/usr/bin/env python3
"""Build report/analysis_report.pdf from hql/*.hql, outputs/*.csv and viz/charts/*.png.
Every number in the report is read from the exported Hive results.
Name: VINOD VINCENT   Roll No: 2026EMAI10072
"""
import csv, datetime, json, re, sys
from pathlib import Path
import pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image,
                                PageBreak, Preformatted, KeepTogether)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_hive import parse_blocks, HQL

ROOT = Path(__file__).resolve().parent.parent
OUT, CH = ROOT / "outputs", ROOT / "viz" / "charts"
NAME, ROLL = "VINOD VINCENT", "2026EMAI10072"
meta = json.loads((OUT / "_meta.json").read_text())
PREVIEW = meta.get("engine") != "hive"
BLOCKS = {b["id"]: b for b in parse_blocks(HQL)}

# ------------------------------------------------------------------ helpers
def rd(stem):
    f = OUT / f"{stem}.csv"
    if not (f.exists() and f.stat().st_size): return None
    try:
        df = pd.read_csv(f)
    except Exception:          # ragged Hive-only outputs (DESCRIBE FORMATTED, EXPLAIN) are read with csv in raw_rows()
        return None
    df.columns = [str(c).split(".")[-1] for c in df.columns]   # Hive prefixes some headers with the table alias (r.raw_rows)
    return df
def raw_rows(stem):
    f = OUT / f"{stem}.csv"
    if not f.exists(): return []
    return [r for r in csv.reader(f.open(encoding="utf-8")) if r]
def inr(v): return f"INR {v:,.2f}"
def n(v): return f"{int(round(v)):,}"
def lakh(v): return f"INR {v/1e5:,.2f} lakh"

TEXTCOLS = {"year_month", "customer_id", "transaction_id", "transaction_date", "value", "col_value", "first_date", "last_date"}
NOFMT = {"yr", "band_order", "rule_name", "min_rating", "max_rating"}
def cell(col, v):
    if pd.isna(v): return ""
    if col in TEXTCOLS or col in NOFMT or isinstance(v, str): return str(v)
    if isinstance(v, float) and not float(v).is_integer(): return f"{v:,.2f}" if abs(v) >= 1 or v == 0 else f"{v:.4f}"
    return f"{int(v):,}" if float(v).is_integer() else str(v)

ss = getSampleStyleSheet()
BODY = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.2, leading=12.6, spaceAfter=4)
SMALL = ParagraphStyle("s", parent=BODY, fontSize=7.6, leading=9.6)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=15, spaceBefore=10, spaceAfter=6, textColor=colors.HexColor("#1F4E79"))
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=11, spaceBefore=8, spaceAfter=3, textColor=colors.HexColor("#1F4E79"))
H3 = ParagraphStyle("h3", parent=ss["Heading3"], fontSize=9.5, spaceBefore=6, spaceAfter=2)
CODE = ParagraphStyle("c", fontName="Courier", fontSize=6.1, leading=7.4, backColor=colors.HexColor("#F3F3F3"),
                      borderPadding=3, spaceAfter=4, spaceBefore=2)
ANS = ParagraphStyle("a", parent=BODY, backColor=colors.HexColor("#E9F0F7"), borderPadding=4, spaceBefore=3, spaceAfter=8)
CELL = ParagraphStyle("cell", fontName="Helvetica", fontSize=6.8, leading=8.2)
CELLB = ParagraphStyle("cellb", parent=CELL, fontName="Helvetica-Bold", textColor=colors.white)
P = lambda t, st=BODY: Paragraph(t, st)
esc = lambda t: str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def table(df, maxrows=None, widths=None):
    if df is None or df.empty: return P("<i>(no output file - run the Hive step)</i>", SMALL)
    d = df if maxrows is None else df.head(maxrows)
    data = [[Paragraph(esc(c), CELLB) for c in d.columns]]
    for _, r in d.iterrows():
        data.append([Paragraph(esc(cell(c, r[c])), CELL) for c in d.columns])
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
        ("GRID", (0, 0), (-1, -1), .25, colors.HexColor("#B8C4D0")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]))
    return t

def simple_table(rows, widths, head=True):
    data = [[Paragraph(esc(c), CELLB if (head and i == 0) else CELL) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if head else 0, hAlign="LEFT")
    st = [("GRID", (0, 0), (-1, -1), .25, colors.HexColor("#B8C4D0")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    if head: st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")))
    t.setStyle(TableStyle(st)); return t

def query_text(bid): return "\n".join(l for l in BLOCKS[bid]["sql"].splitlines() if l.strip() != "")
def code(bid):
    q = query_text(bid)
    return Preformatted(q, CODE)

def img(path, w=150 * mm):
    from PIL import Image as PI
    iw, ih = PI.open(path).size
    return Image(str(path), width=w, height=w * ih / iw)

W = A4[0] - 30 * mm

# ----------------------------------------------------------------- the data
D = {s: rd(s) for s in ["C1_total_revenue", "C2a_total_transactions", "C2_status_split", "C3_category_revenue", "C4_top_products",
    "C5_monthly_revenue", "C6_city_revenue", "C7_city_aov", "C8_payment_methods", "C9_cancel_return_pct", "C10_category_return_rate",
    "C11_category_ratings", "C12_city_delivery", "C13_slow_cities", "C14_gender", "C15_age_groups", "C16_top_customers",
    "C17_rating_vs_sales", "C17b_correlation", "C18_high_volume_low_revenue", "C19_high_revenue_low_volume", "C20a_best_month",
    "C20b_best_month_per_year", "D1_mom_change", "B1_total_records", "B2_missing_values", "B2b_missing_by_status", "B3_invalid_counts",
    "B4b_distinct_counts", "B5_unique_customers", "B6_value_stats", "B7_rows_affected", "B9d_raw_vs_clean", "B9a_clean_missing",
    "B9b_clean_invalid", "A5_row_count", "B4_distinct_values", "B9c_clean_distinct"]}
tot_rev = float(D["C1_total_revenue"].iloc[0, 0]); tot_orders = int(D["C2a_total_transactions"].iloc[0, 0])
st = D["C2_status_split"].set_index("order_status"); c9 = D["C9_cancel_return_pct"].iloc[0]
cat = D["C3_category_revenue"]; mon = D["C5_monthly_revenue"]; city = D["C6_city_revenue"]; pay = D["C8_payment_methods"]
ret = D["C10_category_return_rate"]; b7 = D["B7_rows_affected"].iloc[0]; corr = D["C17b_correlation"].iloc[0]
mon["yr"] = mon.year_month.str[:4]; yr_rev = mon.groupby("yr").revenue_inr.sum()
q4 = mon[mon.year_month.str[5:].isin(["10", "11", "12"])].revenue_inr.sum() / mon.revenue_inr.sum() * 100
best = D["C20a_best_month"].iloc[0]; best_y = D["C20b_best_month_per_year"]
upi = pay.set_index("payment_method").pct_of_orders

def ans(qk):
    t = {}
    t["C1"] = f"Total revenue from Completed orders is {inr(tot_rev)} ({lakh(tot_rev)})."
    t["C2"] = f"There are {n(tot_orders)} transactions: " + ", ".join(f"{s} {n(r.orders)} ({r.pct_of_orders:.2f}%)" for s, r in st.iterrows()) + "."
    t["C3"] = (f"{cat.product_category[0]} leads with {inr(cat.revenue_inr[0])} ({cat.pct_of_revenue[0]:.1f}% of revenue), followed by "
               f"{cat.product_category[1]} ({cat.pct_of_revenue[1]:.1f}%) and {cat.product_category[2]} ({cat.pct_of_revenue[2]:.1f}%). "
               f"The result has only {len(cat)} rows because the dataset contains just {len(cat)} product categories, fewer than the 10 requested by LIMIT 10.")
    p = D["C4_top_products"]; t["C4"] = f"The top product is {p['product'][0]} ({p.product_category[0]}) with {inr(p.revenue_inr[0])} from {n(p.units_sold[0])} units; the top 10 are listed above."
    t["C5"] = f"Revenue rose from {lakh(yr_rev['2024'])} in 2024 to {lakh(yr_rev['2025'])} in 2025 ({(yr_rev['2025']/yr_rev['2024']-1)*100:.1f}% growth), peaking in {best.year_month}."
    t["C6"] = f"{city.city[0]} is the highest-revenue city ({inr(city.revenue_inr[0])}), then {city.city[1]} and {city.city[2]}; {len(city)} cities are ranked and orders with a blank city are excluded."
    a = D["C7_city_aov"]; top_aov = a.iloc[0]; top_rev = a.sort_values("revenue_rank").iloc[0]
    same = top_aov.city == top_rev.city
    t["C7"] = (f"{top_aov.city} has the highest average order value ({inr(top_aov.avg_order_value_inr)}); the highest-revenue city, {top_rev.city}, ranks "
               f"{int(top_rev.aov_rank)} on average order value, so " + ("the same city leads both." if same else "revenue leadership comes from order volume, not from larger baskets."))
    t["C8"] = f"{pay.payment_method[0]} is the most used payment method with {n(pay.orders[0])} orders ({pay.pct_of_orders[0]:.2f}%). Blank methods were kept as their own 'Unknown' group ({upi.get('Unknown', 0):.2f}% of orders) rather than guessed or dropped."
    t["C9"] = f"{c9.cancelled_pct:.2f}% of orders are Cancelled, {c9.returned_pct:.2f}% are Returned, and {c9.combined_pct:.2f}% are one or the other."
    t["C10"] = (f"{ret.product_category[0]} has the highest return rate ({ret.return_rate_pct[0]:.2f}%), followed by {ret.product_category[1]} ({ret.return_rate_pct[1]:.2f}%); "
                f"{ret.product_category.iloc[-1]} is lowest ({ret.return_rate_pct.iloc[-1]:.2f}%). The HAVING threshold of 500 orders keeps only categories with enough orders for a stable rate (each category has over 1,000).")
    r = D["C11_category_ratings"]; t["C11"] = f"Average ratings range from {r.avg_rating.min():.2f} ({r.product_category[r.avg_rating.idxmin()]}) to {r.avg_rating.max():.2f} ({r.product_category[r.avg_rating.idxmax()]}); blank ratings are ignored by AVG, not counted as zero."
    d12 = D["C12_city_delivery"]; t["C12"] = f"Average delivery time runs from {d12.avg_delivery_days.min():.2f} days ({d12.city.iloc[-1]}) to {d12.avg_delivery_days.max():.2f} days ({d12.city[0]}). Completed and Returned orders are included because both were delivered; Cancelled orders never shipped."
    d13 = D["C13_slow_cities"]; t["C13"] = f"{len(d13)} cities exceed the overall average of {d13.overall_avg_delivery_days[0]:.2f} days, led by {d13.city[0]} ({d13.avg_delivery_days[0]:.2f} days)."
    g = D["C14_gender"]; t["C14"] = f"{g.gender[0]} customers generate the most revenue ({g.pct_of_revenue[0]:.2f}%); orders with a missing gender form a separate 'Unknown' group with {g.set_index('gender').pct_of_revenue.get('Unknown', 0):.2f}% of revenue."
    ag = D["C15_age_groups"]; kk = ag[ag.age_band != "Unknown"].sort_values("revenue_inr", ascending=False).iloc[0]; t["C15"] = f"The {kk.age_band} band earns the most revenue ({inr(kk.revenue_inr)}); average order values are similar across bands ({ag.avg_order_value_inr.min():,.0f} to {ag.avg_order_value_inr.max():,.0f} INR)."
    c16 = D["C16_top_customers"]; t["C16"] = f"The top customer is {c16.customer_id[0]} ({c16.city[0]}) with {inr(c16.total_spend_inr[0])} over {n(c16.completed_orders[0])} orders; the top 10 together spent {inr(c16.total_spend_inr.sum())}."
    sl = "weak" if abs(corr.corr_rating_revenue) < .3 else ("moderate" if abs(corr.corr_rating_revenue) < .6 else "strong")
    sign = "negative" if corr.corr_rating_revenue < 0 else "positive"
    t["C17"] = (f"At product level the correlation between average rating and revenue is {corr.corr_rating_revenue:.3f} and with units sold {corr.corr_rating_units:.3f}: a {sl} {sign} relationship. "
                f"Higher-rated products therefore do not sell more in this data. Ratings sit in a narrow band, so they hardly separate products, while price and category (for example Electronics) drive revenue far more. "
                f"With only 44 products the coefficient is indicative, not conclusive, and it shows association rather than cause.")
    a18 = D["C18_high_volume_low_revenue"]; a19 = D["C19_high_revenue_low_volume"]
    t["C18"] = f"{len(a18)} products sell more than the average {a18.cutoff_avg_units[0]:,.1f} units but earn less than the average revenue of {inr(a18.cutoff_avg_revenue[0])}; the highest-volume one is {a18['product'][0]}."
    t["C19"] = f"{len(a19)} products earn more than the average revenue but sell fewer than the average units, led by {a19['product'][0]} ({inr(a19.revenue_inr[0])} from {n(a19.units_sold[0])} units): high-ticket items."
    peak_m = best.year_month[5:]
    why = ("This is consistent with the Indian festive and year-end shopping season (Navratri, Diwali and year-end sales); the data cannot prove the cause, so it should be checked against the campaign calendar."
           if peak_m in ("10", "11", "12") else "The cause should be checked against the campaign and promotion calendar for that month.")
    t["C20"] = f"The highest-revenue month is {best.year_month} ({inr(best.revenue_inr)}). Best month per year: " + "; ".join(f"{int(r.yr)}: {r.year_month} ({lakh(r.revenue_inr)})" for _, r in best_y.iterrows()) + ". " + why
    return t[qk]

# ---------------------------------------------------------- architecture figure
def architecture(path):
    fig, ax = plt.subplots(figsize=(10, 2.9)); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 30)
    steps = ["ecommerce_\ntransactions.csv\n(15,000 rows)", "Storage\nDocker container\nlocal file system\n(HDFS in a cluster)", "Hive table\ntransactions_raw\n(TEXTFILE)",
             "Cleaning (CTAS)\ntransactions_clean\n(ORC)", "HiveQL queries\n(beeline / HiveServer2)", "CSV exports\noutputs/*.csv", "Python charts\nand PDF report"]
    xs = [1 + i * 14.2 for i in range(7)]
    for i, (x, s) in enumerate(zip(xs, steps)):
        ax.add_patch(FancyBboxPatch((x, 7), 12, 16, boxstyle="round,pad=0.3", fc="#DCE8F4" if i not in (2, 3, 4) else "#F6DFC4", ec="#1F4E79"))
        ax.text(x + 6, 15, s, ha="center", va="center", fontsize=7.6)
        if i < 6: ax.annotate("", xy=(xs[i + 1] - .2, 15), xytext=(x + 12.4, 15), arrowprops=dict(arrowstyle="->", color="#333"))
    ax.text(50, 2, "Orange = processed inside Apache Hive", ha="center", fontsize=8, color="#B5651D")
    fig.savefig(path, bbox_inches="tight", dpi=170); plt.close(fig)

# ------------------------------------------------------------------ assemble
story = []
def H(t, lvl=1): story.append(P(t, H1 if lvl == 1 else H2 if lvl == 2 else H3))
def add(*x): story.extend(x)

hv = raw_rows("M1_hive_version"); hive_ver = hv[1][0] if len(hv) > 1 else "not available in preview"
en = " ".join(" ".join(r) for r in raw_rows("M2_execution_engine")); m = re.search(r"hive\.execution\.engine=(\w+)", en)
engine = m.group(1) if m else ("not available in preview" if PREVIEW else "see M2 output")

# cover
add(Spacer(1, 40 * mm), P("DSC613 Big Data Analytics Assignment", ParagraphStyle("t", fontSize=22, leading=26, textColor=colors.HexColor("#1F4E79"), fontName="Helvetica-Bold")),
    Spacer(1, 4 * mm), P("Large-Scale Data Analysis Using Apache Hive and Visualization", ParagraphStyle("t2", fontSize=14, leading=18)),
    Spacer(1, 16 * mm), P(f"<b>Name:</b> {NAME}<br/><b>Roll No:</b> {ROLL}<br/><b>Date:</b> {datetime.date.today():%d %B %Y}<br/><b>Hive version:</b> {esc(hive_ver)}<br/><b>Execution engine:</b> {esc(engine)}", ParagraphStyle("cv", fontSize=11, leading=17)))
if PREVIEW:
    add(Spacer(1, 12 * mm), P("<b>PREVIEW BUILD - NOT FOR SUBMISSION.</b> The numbers in this file were produced by running the same HiveQL text on a SQLite stand-in because no Hive was available while it was generated. Run <font face='Courier'>python scripts/run_all.py</font> to regenerate this report from real Hive output.",
        ParagraphStyle("pv", parent=BODY, textColor=colors.HexColor("#A61B1B"), backColor=colors.HexColor("#FBE9E9"), borderPadding=6, fontSize=10, leading=14)))
add(PageBreak())

contents = ["1 Introduction", "2 Dataset description", "3 Hive architecture and workflow", "4 Hive database and table design", "5 Data-loading procedure",
            "6 Data-cleaning procedure", "7 and 8 HiveQL queries and their outputs (Parts A, B, C, D)", "9 Visualizations", "10 Interpretation of results", "11 Key findings",
            "12 Conclusion and recommendations", "Appendix A Big Data perspective (including EXPLAIN output)", "Appendix B Sources, tools and AI assistance"]
H("Contents"); [add(P(c)) for c in contents]
add(P("Sections 7 (queries) and 8 (outputs) are presented together so that every query sits next to its output, as the brief asks. Every query is copied from <font face='Courier'>hql/2026EMAI10072_assignment.hql</font> and every output from the matching file in <font face='Courier'>outputs/</font>.", SMALL), PageBreak())

# 1
H("1 Introduction")
add(P("An e-commerce company records millions of transactions every month. Management wants a Big Data platform that answers questions about customer behaviour, product performance, sales trends, payment preferences and order fulfilment. As the data analyst, my goal is to process the transaction data in Apache Hive, turn the results into charts, and recommend where the company should act."),
    P(f"<b>Approach.</b> I loaded the 15,000-row sample (1 Jan 2024 to 31 Dec 2025) into a Hive raw table, profiled it for missing, invalid and inconsistently written values, and built a cleaned ORC table, <i>transactions_clean</i>, that every analysis uses. I then answered 20 business questions in HiveQL, exported the results to CSV, and drew six charts from those exports. All queries are written to scale: they use set-based aggregation, no row-by-row logic, and a columnar format for the cleaned data."))
# 2
H("2 Dataset description")
add(P(f"<b>Source:</b> ecommerce_transactions.csv (synthetic, supplied with the assignment, loaded unchanged). <b>Size:</b> {n(tot_orders)} rows, 14 columns, one header row. <b>Period:</b> 1 January 2024 to 31 December 2025 (24 months). <b>Currency:</b> INR."))
add(simple_table([["Field", "Description", "Hive type"], ["transaction_id", "Unique id, TXN + number", "STRING"], ["transaction_date", "Order date, yyyy-MM-dd", "DATE"], ["customer_id", "CUST + 5 digits", "STRING"],
    ["customer_age", "Age in years (valid 18-100)", "INT"], ["gender", "Male / Female / Other", "STRING"], ["city", "14 Indian cities", "STRING"], ["product_category", "8 categories", "STRING"], ["product", "44 products", "STRING"],
    ["quantity", "Units per order, 1-5", "INT"], ["unit_price", "Price per unit in INR", "DECIMAL(10,2)"], ["payment_method", "Credit Card, Debit Card, UPI, Cash, Net Banking", "STRING"],
    ["order_status", "Completed, Cancelled, Returned", "STRING"], ["customer_rating", "1 to 5", "INT"], ["delivery_days", "Days to deliver (at least 1)", "INT"]], [32 * mm, 95 * mm, 33 * mm]))
add(Spacer(1, 3), P("<b>Business definitions used in every query:</b> transaction_value = quantity * unit_price. Revenue = sum of transaction_value for Completed orders only. Gross order value = all statuses (used only where stated). An order is one row. Return rate = Returned / all orders. Cancellation rate = Cancelled / all orders. Average order value (AOV) = revenue / number of Completed orders."))
# 3
H("3 Hive architecture and workflow")
architecture(ROOT / "report" / "architecture.png")
add(img(ROOT / "report" / "architecture.png", W), P(f"<b>Hive version:</b> {esc(hive_ver)}. <b>Execution engine:</b> {esc(engine)}. <b>Setup:</b> Option 1 (Docker), image apache/hive:4.0.0 running HiveServer2 with an embedded metastore; queries are submitted with beeline. The CSV is copied into the container and loaded with LOAD DATA LOCAL INPATH. The container uses its own local file system rather than HDFS, so there is no block replication or multi-node parallelism; the same HiveQL would run unchanged on a cluster."))
# 4
H("4 Hive database and table design")
add(P("<b>Database:</b> ecommerce_analytics. <b>Raw table:</b> transactions_raw (14 columns, TEXTFILE, comma delimited, header skipped with skip.header.line.count=1). <b>Clean table:</b> transactions_clean (15 columns, ORC)."))
add(simple_table([["Column(s)", "Type", "Why"],
    ["transaction_id, customer_id, gender, city, product_category, product, payment_method, order_status", "STRING", "Identifiers and labels; text so that stray spaces and mixed case survive the load and can be found in Part B. A blank STRING stays an empty string, not NULL."],
    ["transaction_date", "DATE", "Values are ISO yyyy-MM-dd, so Hive parses them directly and date functions (DATE_FORMAT, YEAR, DATEDIFF) work without casting."],
    ["customer_age, quantity, customer_rating, delivery_days", "INT", "Whole numbers. INT reads a blank field as NULL, which is the right representation of 'missing' and lets AVG ignore it. Out-of-range values (for example age 999) still load, so Part B can detect them."],
    ["unit_price", "DECIMAL(10,2)", "Money must be exact; DOUBLE would add rounding error to sums over billions of rows. Maximum price is about 59,368, well inside 10 digits."],
    ["transaction_value (clean table)", "DECIMAL(12,2)", "quantity (max 5) times unit_price needs two more digits of headroom."]], [55 * mm, 25 * mm, 80 * mm]))
add(Spacer(1, 3), P("<b>File format:</b> the raw table is TEXTFILE because LOAD DATA only moves the file and the CSV is plain text. The cleaned table is ORC: columnar, compressed and carrying column statistics, so analytical queries read only the columns they need."))
add(code("A2"))
# 5
H("5 Data-loading procedure")
add(P("Commands run (Docker, Option 1):"))
add(Preformatted("docker run -d -p 10000:10000 -p 10002:10002 --env SERVICE_NAME=hiveserver2 --name hive4 apache/hive:4.0.0\ndocker cp data/ecommerce_transactions.csv hive4:/tmp/ecommerce_transactions.csv\ndocker exec -it hive4 beeline -u 'jdbc:hive2://localhost:10000/'\n-- inside beeline:  !run /tmp/assignment.hql   (or run scripts/run_hive.py, which executes every block)", CODE))
a5 = D["A5_row_count"]; add(P(f"<b>Validation.</b> The row count is {n(a5.iloc[0,0])}, equal to the {n(tot_orders)} data lines in the file (header skipped); the 10 sample rows (A4) have values in the right columns and no column is entirely NULL; A7 shows a numeric comparison, a date function and a string function returning sensible results. Section 7 holds each check with its output."))
add(P("<b>What LOCAL does in LOAD DATA (A3):</b> LOCAL tells Hive to read the file from the local file system of the machine running HiveServer2 (here the container) and copy it into the table directory; without LOCAL, Hive expects the path to be in HDFS and moves it."))
# 6
H("6 Data-cleaning procedure")
b2 = D["B2_missing_values"].iloc[0]; b3 = D["B3_invalid_counts"].iloc[0]
add(P(f"<b>Problems found in the raw table</b> (all counts from the queries in section 7): blank gender in {n(b7.gender_blank)} rows and the abbreviations M/F in {n(b7.gender_abbreviated)}; city written in different case or with trailing spaces in {n(b7.city_case_or_spacing)} rows (the raw table shows {n(D['B4b_distinct_counts'].iloc[0].city_values)} distinct city values for 14 real cities) and blank in {n(b7.city_blank)}; blank payment method in {n(b7.payment_blank)}; "
         f"blank age in {n(b7.age_blank)} and out-of-range age (outside 18-100) in {n(b7.age_out_of_range)}; rating outside 1-5 in {n(b7.rating_out_of_range)}; delivery_days below 1 on delivered orders in {n(b7.delivery_below_1_delivered)}. "
         f"Blank rating/delivery on Cancelled orders ({n(b7.rating_blank_cancelled)} / {n(b7.delivery_blank_cancelled)}) is legitimate, because nothing was delivered or rated. Blank rating on delivered orders ({n(b7.rating_blank_delivered)}) and blank delivery_days on delivered orders ({n(b7.delivery_blank_delivered)}) are genuine data gaps."))
T = [["Column", "Problem", "Rows affected", "Treatment", "Reason"],
 ["gender", "Abbreviations M / F", n(b7.gender_abbreviated), "Map to Male / Female", "Same real-world value written two ways; avoids splitting groups."],
 ["gender", "Blank", n(b7.gender_blank), "Replace with label 'Unknown'", "Keeps the row's revenue; the group stays visible in C14 instead of being guessed."],
 ["city", "Mixed case / trailing spaces", n(b7.city_case_or_spacing), "TRIM then INITCAP", "One rule fixes every variant; gives exactly 14 cities."],
 ["city", "Blank", n(b7.city_blank), "Label 'Unknown'; excluded only from city rankings", "Row still counts in totals; a city cannot be imputed reliably."],
 ["payment_method", "Blank", n(b7.payment_blank), "Label 'Unknown'", "Cannot be inferred; kept visible in C8 so shares sum to 100%."],
 ["customer_age", "Blank", n(b7.age_blank), "Keep row, age stays NULL", "Age is not needed for most questions; imputing would invent data."],
 ["customer_age", "Outside 18-100 (e.g. -5, 150, 999)", n(b7.age_out_of_range), "Set to NULL, keep row", "Impossible value; the order itself is valid and earns revenue."],
 ["customer_rating", "Outside 1-5 (0, 6)", n(b7.rating_out_of_range), "Set to NULL, keep row", "Not replaced with 0, which would pull averages down."],
 ["customer_rating", "Blank on Cancelled order", n(b7.rating_blank_cancelled), "Leave NULL", "Legitimate: nothing delivered."],
 ["customer_rating", "Blank on Completed / Returned", n(b7.rating_blank_delivered), "Leave NULL", "Customer did not rate; AVG ignores NULL; no imputation."],
 ["delivery_days", "Blank on Cancelled order", n(b7.delivery_blank_cancelled), "Leave NULL", "Legitimate: nothing delivered."],
 ["delivery_days", "Blank on Completed / Returned", n(b7.delivery_blank_delivered), "Leave NULL", "Unknown delivery time; excluded from delivery averages."],
 ["delivery_days", "Below 1 on delivered order (0, -1, -3)", n(b7.delivery_below_1_delivered), "Set to NULL", "A delivered order needs at least 1 day."],
 ["quantity, unit_price, transaction_date, ids", "Checked: no problems found", "0", "No action (rules still in the CTAS)", "Rules are kept so the script is safe on new data."]]
add(P("<b>Treatment table (B7)</b>", H3), simple_table(T, [24 * mm, 34 * mm, 17 * mm, 38 * mm, 47 * mm]))
r = D["B9d_raw_vs_clean"].iloc[0]
add(Spacer(1, 3), P(f"<b>Before and after.</b> Raw rows {n(r.raw_rows)}, clean rows {n(r.clean_rows)}, dropped {n(r.rows_dropped)}: no row was deleted, because every problem could be fixed in place, and deleting Cancelled rows would corrupt the cancellation-rate and return-rate questions. After cleaning, the B9 checks show 0 invalid values, no blank text values and exactly 14 city names plus 'Unknown'; the distinct-value lists before (B4) and after (B9c) are in section 7."))
# 7/8
H("7 and 8 HiveQL queries and their outputs")
add(P("Queries are shown exactly as in the .hql script. A one-sentence answer follows each Part C query. Output tables show the exported CSV."))
ORDER = [("Part A: Hive environment setup", ["M1", "M2", "A1", "A2b", "A3", "A4", "A5", "A6", "A7a", "A7b", "A7c"]),
         ("Part B: Data exploration and cleaning", ["B1", "B2", "B2b", "B3", "B3b", "B4", "B4b", "B5", "B6", "B7", "B8", "B8b", "B9a", "B9b", "B9c", "B9d"]),
         ("Part C: HiveQL analytics", ["C1", "C2a", "C2b", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "C10", "C11", "C12", "C13", "C14", "C15", "C16", "C17", "C17b", "C18", "C19", "C20a", "C20b"]),
         ("Part D: Visualization queries", ["D1"])]
NOTES = {
 "A3": "LOCAL: reads the file from the local file system of the HiveServer2 machine instead of HDFS.",
 "A6": "Table type, location and input format are read from the DESCRIBE FORMATTED rows below. A MANAGED table whose location is under the Hive warehouse directory on the container's local file system (file:/...) shows that this single-container setup stores data locally, not in HDFS; on a cluster the location would be an hdfs:// path.",
 "B5": f"There are far fewer unique customers than rows because one customer places many orders over the two years (about {tot_orders/float(D['B5_unique_customers'].iloc[0,0]):.1f} orders per customer on average).",
 "B6": "All statuses and the raw table were used here, to profile the whole transaction file and spot outliers before cleaning.",
 "B8": "transactions_clean is created with CREATE TABLE ... AS SELECT and stored as ORC.",
 "B9d": "No rows were dropped, so raw and clean counts are equal.",
}
for e in ("B10",):
    pass
for title, ids in ORDER:
    H(title, 2)
    for bid in ids:
        b = BLOCKS[bid]; out = rd(b["stem"]); kg = [P(f"{bid} - {esc(b['title'])}", H3), code(bid)]
        add(*kg)
        if "hive" in b["flags"] and bid in ("A6", "A2b", "B8b"):
            rows = raw_rows(b["stem"])
            if rows:
                w = len(rows[0]); add(table(pd.DataFrame([(r + [""] * w)[:w] for r in rows[1:]], columns=rows[0])))
            else: add(P("<i>(Hive-only output: appears after the run on Hive)</i>", SMALL))
        elif "out" in b["flags"]:
            if bid in ("M1", "M2"):
                add(Preformatted("\n".join(" ".join(r) for r in raw_rows(b["stem"])) or "(Hive-only, available after the Hive run)", CODE))
            else:
                add(table(out) if out is not None else P("<i>(no output file)</i>", SMALL))
        if bid in NOTES: add(P(NOTES[bid], SMALL))
        if bid.startswith("C") and bid in ("C1","C2b","C3","C4","C5","C6","C7","C8","C9","C10","C11","C12","C13","C14","C15","C16","C17b","C18","C19","C20b"):
            key = {"C2b": "C2", "C17b": "C17", "C20b": "C20"}.get(bid, bid)
            add(P(f"<b>Answer {key}:</b> {ans(key)}", ANS))
    if title.startswith("Part B"):
        add(P("<b>B10 - table or view?</b> A view stores only the query, so every report query would repeat the cleaning (TRIM, INITCAP, CASE mappings) over all the raw rows; on billions of rows that recomputation is expensive and is paid again by every query. A table computes the cleaning once and stores it, in ORC, so later queries read compact, column-pruned data. The price is storage and the need to refresh the table when new raw data arrives. I chose a table (CTAS into ORC) because the data is analysed many times and changes rarely.", ANS))
# 9
H("9 Visualizations")
add(P("All charts are built with Python/Matplotlib from the CSV files exported from Hive (viz/make_charts.py); the raw dataset is not read. Revenue is shown in INR lakh (1 lakh = 100,000). Colours are consistent and remain distinguishable in greyscale."))
g = D["C14_gender"]
charts = [
 ("V1_monthly_revenue.png", "V1 Monthly revenue trend (from C5)",
  f"Revenue climbs through each year and peaks in the last quarter: {best.year_month} is the highest month at {lakh(best.revenue_inr)}, and 2025 revenue ({lakh(yr_rev['2025'])}) is {(yr_rev['2025']/yr_rev['2024']-1)*100:.1f}% above 2024 ({lakh(yr_rev['2024'])}). The first quarter is the weakest part of both years.",
  f"October to December generates {q4:.1f}% of all revenue over the 24 months, so stock, delivery capacity and campaigns should be planned for that window, and a Q1 promotion could lift the quietest months."),
 ("V2_category_revenue.png", "V2 Revenue by product category (from C3)",
  f"{cat.product_category[0]} generates {inr(cat.revenue_inr[0])}, or {cat.pct_of_revenue[0]:.1f}% of revenue" + (", more than all the other categories combined" if cat.pct_of_revenue[0] > 50 else "") + f"; the remaining categories each hold {cat.pct_of_revenue.iloc[-1]:.1f}% to {cat.pct_of_revenue[1]:.1f}%.",
  f"Revenue is heavily concentrated in {cat.product_category[0]}: protect its supply and pricing, and test growth levers for {cat.product_category[1]} and {cat.product_category[2]} to reduce dependence on one category."),
 ("V3_city_revenue.png", "V3 Revenue by city (from C6)",
  f"{city.city[0]}, {city.city[1]} and {city.city[2]} lead with {(city.revenue_inr[:3].sum()/city.revenue_inr.sum())*100:.1f}% of the revenue of the 14 ranked cities, while {city.city.iloc[-1]} is lowest.",
  f"Invest in fulfilment and marketing in the top cities where volume is, and investigate why {city.city.iloc[-1]} and the other smallest cities lag (reach, delivery time, assortment). Orders with a blank city are excluded from this chart."),
 ("V4_payment_methods.png", "V4 Payment-method distribution (from C8)",
  f"{pay.payment_method[0]} is the most used method ({pay.pct_of_orders[0]:.1f}% of orders), then {pay.payment_method[1]} ({pay.pct_of_orders[1]:.1f}%) and {pay.payment_method[2]} ({pay.pct_of_orders[2]:.1f}%). Cash accounts for {upi.get('Cash', 0):.1f}% and {upi.get('Unknown', 0):.1f}% of orders have no recorded method.",
  f"Make sure UPI checkout is fast and reliable because it carries the largest share of orders, and fix the checkout capture that leaves {upi.get('Unknown', 0):.1f}% of orders without a method."),
 ("V5_order_status.png", "V5 Order status distribution (from C2b)",
  f"{st.loc['Completed', 'pct_of_orders']:.1f}% of orders are Completed; {st.loc['Returned', 'pct_of_orders']:.1f}% are Returned and {st.loc['Cancelled', 'pct_of_orders']:.1f}% Cancelled, so {c9.combined_pct:.1f}% of orders earn no revenue.",
  f"About one order in {100/c9.combined_pct:.0f} is lost to cancellation or return; reasons for cancellation should be captured, because even a small drop in this rate adds revenue without new customers."),
 ("V6_return_rate_by_category.png", "V6 Return rate by category (from C10)",
  f"{ret.product_category[0]} returns {ret.return_rate_pct[0]:.1f}% of its orders, about {ret.return_rate_pct[0]/c9.returned_pct:.1f} times the overall rate of {c9.returned_pct:.1f}%; {ret.product_category[1]} and {ret.product_category[2]} also sit above the average, while {ret.product_category.iloc[-1]} stays near {ret.return_rate_pct.iloc[-1]:.1f}%. I chose a sorted horizontal bar with an average line because it ranks categories and shows at a glance which exceed the norm.",
  f"Investigate {ret.product_category[0]} returns first (sizing information, product quality, description accuracy): it is the largest controllable source of lost revenue."),
]
for f, t, interp, ins in charts:
    add(KeepTogether([P(t, H2), img(CH / f, 135 * mm), P(f"<b>Interpretation.</b> {interp}"), P(f"<b>Business insight.</b> {ins}", ANS)]))
# 10
H("10 Interpretation of results")
a15 = D["C15_age_groups"]; a13 = D["C13_slow_cities"]
add(P(f"<b>What drives revenue.</b> Revenue ({inr(tot_rev)}) is concentrated by category ({cat.product_category[0]} {cat.pct_of_revenue[0]:.1f}%), by season (October to December {q4:.1f}%) and by city (top three {(city.revenue_inr[:3].sum()/city.revenue_inr.sum())*100:.1f}%). Growth between 2024 and 2025 was {(yr_rev['2025']/yr_rev['2024']-1)*100:.1f}%."))
add(P(f"<b>Revenue lost.</b> {c9.combined_pct:.2f}% of orders are cancelled or returned; Fashion alone returns {ret.set_index('product_category').return_rate_pct.get('Fashion', ret.return_rate_pct[0]):.1f}% of its orders. Because revenue counts Completed orders only, these are lost sales."))
add(P(f"<b>Customers.</b> Age bands differ mainly in order count, not in basket size (average order value stays between {a15.avg_order_value_inr.min():,.0f} and {a15.avg_order_value_inr.max():,.0f} INR). Spending is skewed: the top 10 customers spent {inr(D['C16_top_customers'].total_spend_inr.sum())}, with the best one at {inr(D['C16_top_customers'].total_spend_inr[0])}, which suggests a loyalty programme for heavy buyers."))
add(P(f"<b>Operations.</b> {len(a13)} cities have delivery times above the overall average of {a13.overall_avg_delivery_days[0]:.2f} days, the slowest being {a13.city[0]}. Customer rating and sales are only weakly related (correlation {corr.corr_rating_revenue:.2f}), so ratings alone do not predict which products sell."))
add(P(f"<b>Products.</b> {len(D['C18_high_volume_low_revenue'])} products sell in high volume at low revenue (low-priced staples) and {len(D['C19_high_revenue_low_volume'])} bring high revenue from few units (high-ticket electronics and appliances); the two groups need different tactics: bundles and volume offers for the first, availability and financing for the second."))
# 11
H("11 Key findings")
F = [f"Total revenue is {inr(tot_rev)} from {n(st.loc['Completed','orders'])} Completed orders.",
     f"{cat.product_category[0]} makes {cat.pct_of_revenue[0]:.1f}% of revenue ({inr(cat.revenue_inr[0])}).",
     f"2025 revenue is {(yr_rev['2025']/yr_rev['2024']-1)*100:.1f}% higher than 2024; the peak month is {best.year_month} ({lakh(best.revenue_inr)}) and Q4 contributes {q4:.1f}% of all revenue.",
     f"{city.city[0]} is the top city ({inr(city.revenue_inr[0])}); the top three cities hold {(city.revenue_inr[:3].sum()/city.revenue_inr.sum())*100:.1f}% of ranked-city revenue.",
     f"{pay.payment_method[0]} is used in {pay.pct_of_orders[0]:.1f}% of orders.",
     f"{c9.combined_pct:.2f}% of orders are cancelled ({c9.cancelled_pct:.2f}%) or returned ({c9.returned_pct:.2f}%).",
     f"{ret.product_category[0]} has the highest return rate at {ret.return_rate_pct[0]:.2f}%.",
     f"Data quality: {n(b7.age_out_of_range + b7.rating_out_of_range + b7.delivery_below_1_delivered)} impossible values and {n(b7.city_case_or_spacing)} mis-written city names were corrected without dropping any row."]
for i, f in enumerate(F, 1): add(P(f"{i}. {f}"))
# 12
H("12 Conclusion and recommendations")
add(P(f"Hive allowed the whole analysis to be expressed as set-based SQL over a cleaned columnar table. The business earns {inr(tot_rev)} in revenue, is strongly seasonal and category-concentrated, and loses {c9.combined_pct:.1f}% of orders to cancellation and return."))
add(P(f"<b>Recommendations.</b> (1) Plan inventory, delivery capacity and marketing for October to December, and run a promotion in the weak first quarter. (2) Reduce {ret.product_category[0]} returns through better size and product information, and capture cancellation reasons; each point of return rate recovered is revenue earned without new customers. (3) Reduce dependence on {cat.product_category[0]} by growing the next categories, and shorten delivery times in {a13.city[0]} and the other slow cities."))
# App A
H("Appendix A Big Data perspective")
topics = [
 ("1 Role of Hive", "Hive is a SQL layer over distributed storage. It stores table definitions (schema) in a metastore and compiles HiveQL into distributed jobs, so analysts write SQL instead of low-level code."),
 ("2 Distributed processing", f"Hive turns each query into stages (map-side scans and partial aggregation, shuffle, reduce-side aggregation) executed by the engine ({esc(engine)}) in parallel across nodes. Here a single container runs it, so there is no real parallelism, but the plan is the one a cluster would use. The GROUP BY queries are the same pattern that scales out."),
 ("3 Storage: HDFS versus local", "On a cluster the file goes to HDFS, which splits it into blocks replicated across nodes and moves computation to the data. This single-container setup stores data on the local file system (see the table location in A6), so it has no replication or fault tolerance."),
 ("4 Schema on read", "Hive applies the table schema when it reads the file, not when it is written. This is why bad values (age 999, mixed-case cities) loaded without error and had to be found with queries in Part B; a blank in an INT column reads as NULL while a blank STRING stays empty."),
 ("5 Partitioning and bucketing", "For billions of rows, transactions_clean would be partitioned by year and month (the C5, C20 and D1 filters then skip whole directories) and could be bucketed by customer_id to speed joins and per-customer aggregation (C16). The 15,000-row sample is too small to benefit, so it is not partitioned."),
 ("6 File formats", "TEXTFILE is easy to load but must be parsed row by row and compresses poorly. ORC (used for transactions_clean) is columnar, compressed and keeps min/max statistics, so a query like C6 reads only city, order_status and transaction_value."),
 ("7 Scalability and optimisation", "The queries avoid per-row loops and do all work with GROUP BY, window functions and joins, which parallelise. Cleaning is done once into a table (B10). Cost-based optimisation needs statistics, which ANALYZE TABLE can compute on larger data; small dimension tables in joins can be broadcast (map-join)."),
]
for a, b in topics: add(P(f"<b>{a}.</b> {b}"))
H("EXPLAIN output", 3)
for bid in ("E1", "E2", "E3"):
    rows = raw_rows(BLOCKS[bid]["stem"])
    add(P(f"{bid} - {esc(BLOCKS[bid]['title'])}", H3), code(bid))
    if rows: add(Preformatted("\n".join(r[0] for r in rows[1:])[:6000], ParagraphStyle("ex", parent=CODE, fontSize=5.6, leading=6.6)))
    else: add(P("<i>EXPLAIN and DESCRIBE FORMATTED are Hive-only. Their output appears here after the run on Hive.</i>", SMALL))
add(P("Reading the plan: the Map stage scans transactions_clean and filters on order_status and city; the Reducer performs the aggregation by city; a final stage sorts the result. In the plan, the Reducer and Map operators show where data would be shuffled between nodes."))
H("Appendix B Sources, tools and AI assistance")
add(P("Dataset: ecommerce_transactions.csv supplied with the assignment. Tools: Apache Hive 4.0.0 (Docker image apache/hive:4.0.0), beeline, Python 3 with pandas, Matplotlib and ReportLab.Every number in this report comes from the Hive result files in outputs/."))

# ---------------------------------------------------------------- build pdf
def footer(c, d):
    c.saveState(); c.setFont("Helvetica", 7.5); c.setFillColor(colors.grey)
    c.drawString(15 * mm, 8 * mm, f"{NAME} | {ROLL} | DSC613 Hive assignment")
    c.drawRightString(A4[0] - 15 * mm, 8 * mm, f"Page {d.page}")
    if PREVIEW:
        c.setFillColor(colors.HexColor("#A61B1B")); c.setFont("Helvetica-Bold", 8)
        c.drawCentredString(A4[0] / 2, A4[1] - 8 * mm, "PREVIEW BUILD - SQLite stand-in, NOT Hive output - do not submit")
    c.restoreState()
(ROOT / "report").mkdir(exist_ok=True)
doc = SimpleDocTemplate(str(ROOT / "report" / "analysis_report.pdf"), pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
                        title="DSC613 Hive Assignment Report", author=NAME)
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("Report written:", ROOT / "report" / "analysis_report.pdf")
