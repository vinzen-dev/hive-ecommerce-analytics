# E-commerce Analytics with Apache Hive

An end-to-end analytics pipeline on **Apache Hive 4.0 (Tez)** running in Docker. It loads 15,000 e-commerce transactions, profiles and cleans the data, answers 20+ business questions in HiveQL, and produces charts and a PDF report. One command runs the whole pipeline.

![Architecture](report/architecture.png)

## Highlights

- **60+ HiveQL queries** covering data loading, data-quality profiling, cleaning, aggregation, CTEs, joins, window functions (`RANK`, `ROW_NUMBER`, and `LAG` for month-over-month change) and `corr()`
- **Raw → clean layers.** The raw CSV is read as a text table, cleaned with rule-based fixes, and written to an **ORC** table. Bad values become `NULL`; no row is deleted (15,000 raw = 15,000 clean).
- **Automated pipeline.** `run_all.py` starts HiveServer2 in Docker, runs the `.hql` block by block through beeline, saves each result as a CSV, draws the charts and builds the report.
- **Query plans included.** `EXPLAIN` output for an aggregation and a join is saved in `outputs/E1_*` and `outputs/E2_*`.

## Key findings

| Question | Result |
|---|---|
| Total revenue (completed orders) | ₹4.45 crore |
| Revenue growth, 2024 → 2025 | +25.0% |
| Largest category | Electronics, 50.1% of revenue |
| Best month | October 2025 (₹28.4 lakh) |
| Top city by revenue | Mumbai, then Delhi and Bengaluru |
| Most-used payment method | UPI, 36.7% of orders |
| Cancelled + returned orders | 14.9% of all orders |
| Highest return rate | Fashion, 15.2% |
| Rating vs units sold | Weak negative correlation (−0.18): higher ratings do not drive sales |

The full analysis is in [`report/analysis_report.pdf`](report/analysis_report.pdf).

## Data cleaning

Profiling (Part B) found these issues. Each was fixed by a rule, and every fix is counted in `outputs/B7_rows_affected.csv`:

- Gender written as abbreviations (`M`/`F`) or left blank → standardised, blanks labelled `Unknown`
- City names with inconsistent case or spacing → trimmed and title-cased; blank cities labelled `Unknown`
- Blank payment methods → `Unknown`
- Impossible ages, ratings outside 1–5 and delivery times below 1 day → set to `NULL`

Revenue is defined as `quantity × unit_price` for **Completed** orders only.

## Project layout

| Path | Contents |
|---|---|
| `hql/ecommerce_analytics.hql` | All queries in order. Each block starts with a `-- @@` marker naming its output file |
| `scripts/run_all.py` | One command: start Hive → run queries → charts → report |
| `scripts/run_hive.py` | Runs the `.hql` block by block through beeline and saves each result to `outputs/` |
| `scripts/build_report.py` | Builds the PDF report from the queries, outputs and charts |
| `viz/make_charts.py`, `viz/visualisation.ipynb` | Six Matplotlib charts, reading only from `outputs/` |
| `outputs/` | One CSV per query, plus the beeline run log and Hive version and engine |
| `report/` | PDF report and architecture diagram |
| `data/` | Place the dataset here (see `data/README.md`) |

## How to run

Requirements: Docker Desktop, Python 3, and `pip install -r requirements.txt`.

```bash
# 1. Put ecommerce_transactions.csv in data/
# 2. Run everything (the first Hive start takes 1–3 minutes)
python scripts/run_all.py
```

Or step by step:

```bash
docker run -d -p 10000:10000 -p 10002:10002 --env SERVICE_NAME=hiveserver2 --name hive4 apache/hive:4.0.0
python scripts/run_hive.py --engine hive      # run queries, export CSVs
python viz/make_charts.py                     # charts
python scripts/build_report.py                # PDF report
```

To use an existing Hive cluster instead of Docker:

```bash
python scripts/run_hive.py --engine hive --beeline-cmd beeline --jdbc-url jdbc:hive2://<host>:10000/default
```

Change the `LOAD DATA` path in block A3 of the `.hql` to match your environment.

## Environment used for the published results

Hive 4.0.0 (`apache/hive:4.0.0`, execution engine Tez), HiveServer2 with an embedded metastore, a single Docker container on the local file system (no HDFS), Windows 11, Python 3.14.

## Limitations

- A single container on local storage, so there is no real distribution. The queries are written so that they would scale to a cluster.
- No partitioning or bucketing: the dataset is small. On real data volumes, partitioning the clean table by month would be the next step.

## Notes

Built as part of the DSC613 Big Data Analytics course in the eMTech (AI, ML & Data Science) programme at IIIT Kottayam.

Generative AI (Anthropic's Claude) helped write the HiveQL, the helper scripts, the chart code and the report text. I ran, checked and reviewed all of it.

**Author:** Vinod Vincent · [GitHub](https://github.com/vinzen-dev)
