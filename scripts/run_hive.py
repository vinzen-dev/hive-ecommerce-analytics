#!/usr/bin/env python3
"""Run the .hql script block by block and save every result as outputs/<stem>.csv.

Name: VINOD VINCENT   Roll No: 2026EMAI10072

Engines
-------
  --engine hive     (the real submission)  runs each block through beeline.
                    Either inside the Docker container (--container hive4, default)
                    or with a local beeline (--beeline-cmd "beeline" --jdbc-url ...).
  --engine preview  runs the SAME query text on Python's built-in SQLite, with a few
                    helper functions that imitate Hive functions.  Only used to
                    check the query logic when no Hive is available.  Its output is
                    stamped "preview" and the report shows a banner.  Do NOT submit it.
"""
import argparse, csv, datetime, json, os, re, shutil, sqlite3, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HQL = ROOT / "hql" / "ecommerce_analytics.hql"
OUT = ROOT / "outputs"
CSV = ROOT / "data" / "ecommerce_transactions.csv"
MARK = re.compile(r"^--\s*@@\s*(.+)$")


def parse_blocks(path):
    blocks, cur = [], None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = MARK.match(line.strip())
        if m:
            parts = [p.strip() for p in m.group(1).split("|")]
            parts += [""] * (4 - len(parts))
            cur = {"id": parts[0], "stem": parts[1], "title": parts[2],
                   "flags": {f.strip() for f in parts[3].split(",") if f.strip()}, "lines": []}
            blocks.append(cur)
        elif cur is not None:
            cur["lines"].append(line)
    for b in blocks:
        b["sql"] = "\n".join(b["lines"]).strip()
    return blocks


# ----------------------------------------------------------------- real Hive
def run_hive(blocks, a):
    OUT.mkdir(exist_ok=True)
    dock = a.beeline_cmd is None

    def sh(cmd, **kw):
        return subprocess.run(cmd, capture_output=True, text=True, **kw)

    if dock:
        r = sh(["docker", "cp", str(CSV), f"{a.container}:/tmp/ecommerce_transactions.csv"])
        if r.returncode:
            sys.exit("docker cp failed (is the container running?):\n" + r.stderr)
        beeline = ["docker", "exec", a.container, "beeline"]
    else:
        beeline = a.beeline_cmd.split()
    log = []
    tmp = Path(tempfile.mkdtemp())
    for b in blocks:
        body = b["sql"]
        if "nodb" not in b["flags"]:
            body = "USE ecommerce_analytics;\n" + body
        f = tmp / "blk.hql"
        f.write_text(body + "\n", encoding="utf-8")
        target = str(f)
        if dock:
            r = sh(["docker", "cp", str(f), f"{a.container}:/tmp/blk.hql"])
            target = "/tmp/blk.hql"
        cmd = beeline + ["-u", a.jdbc_url, "--silent=true", "--outputformat=csv2", "-f", target]
        print(f"[{b['id']}] {b['title']}")
        r = sh(cmd)
        log.append(f"### {b['id']} {b['title']}\n{r.stderr.strip()}\n")
        if r.returncode:
            sys.stderr.write(r.stdout + r.stderr)
            sys.exit(f"Block {b['id']} failed - see the message above.")
        if "out" in b["flags"]:
            (OUT / f"{b['stem']}.csv").write_text(r.stdout, encoding="utf-8")
    (OUT / "hive_run.log").write_text("\n".join(log), encoding="utf-8")
    # full top-to-bottom run in beeline's normal table format (for screenshots / evidence)
    if dock:
        sh(["docker", "cp", str(HQL), f"{a.container}:/tmp/assignment.hql"])
        r = sh(beeline + ["-u", a.jdbc_url, "-f", "/tmp/assignment.hql"])
    else:
        r = sh(beeline + ["-u", a.jdbc_url, "-f", str(HQL)])
    (OUT / "hive_console_log.txt").write_text(r.stdout + "\n" + r.stderr, encoding="utf-8")
    ver = (OUT / "M1_hive_version.csv").read_text().strip().splitlines()
    meta = {"engine": "hive", "hive_version": ver[-1].strip('"') if ver else "unknown",
            "generated": datetime.datetime.now().isoformat(timespec="seconds")}
    (OUT / "_meta.json").write_text(json.dumps(meta, indent=1))
    print("Done. Outputs in", OUT)


# ------------------------------------------------------------ preview engine
class Corr:
    def __init__(self): self.x = []; self.y = []
    def step(self, a, b):
        if a is not None and b is not None: self.x.append(a); self.y.append(b)
    def finalize(self):
        n = len(self.x)
        if n < 2: return None
        mx, my = sum(self.x) / n, sum(self.y) / n
        sxy = sum((a - mx) * (b - my) for a, b in zip(self.x, self.y))
        sxx = sum((a - mx) ** 2 for a in self.x); syy = sum((b - my) ** 2 for b in self.y)
        return sxy / (sxx * syy) ** 0.5 if sxx and syy else None


def date_format(d, fmt):
    if d is None: return None
    return {"yyyy-MM": d[:7], "yyyy": d[:4], "MM": d[5:7]}[fmt]


def datediff(a, b):
    f = lambda s: datetime.date.fromisoformat(s)
    return (f(a) - f(b)).days


def fmt(v):
    if isinstance(v, float):
        s = ("%.6f" % v).rstrip("0").rstrip(".")
        return s if s not in ("", "-0") else "0"
    return "" if v is None else v


def run_preview(blocks, a):
    OUT.mkdir(exist_ok=True)
    db = sqlite3.connect(":memory:")
    db.create_function("initcap", 1, lambda s: None if s is None else s.title())
    db.create_function("year", 1, lambda d: None if d is None else int(d[:4]))
    db.create_function("month", 1, lambda d: None if d is None else int(d[5:7]))
    db.create_function("date_format", 2, date_format)
    db.create_function("datediff", 2, datediff)
    db.create_aggregate("corr", 2, Corr)
    db.execute("""CREATE TABLE transactions_raw (transaction_id TEXT, transaction_date TEXT,
        customer_id TEXT, customer_age INT, gender TEXT, city TEXT, product_category TEXT,
        product TEXT, quantity INT, unit_price REAL, payment_method TEXT, order_status TEXT,
        customer_rating INT, delivery_days INT)""")
    for b in blocks:
        if "hive" in b["flags"] or b["id"] in ("A1", "A2"):
            continue
        sql = "\n".join(l for l in b["sql"].splitlines() if not l.strip().startswith("--"))
        if b["id"] == "A3":
            with open(CSV, newline="", encoding="utf-8") as fh:
                rd = csv.reader(fh); next(rd)
                rows = []
                for r in rd:
                    for i in (3, 8, 9, 12, 13):  # numeric columns: blank -> NULL (as Hive does)
                        r[i] = None if r[i].strip() == "" else (float(r[i]) if i == 9 else int(r[i]))
                    rows.append(r)
            db.executemany("INSERT INTO transactions_raw VALUES (%s)" % ",".join("?" * 14), rows)
            continue
        sql = sql.replace("STORED AS ORC", "")
        sql = re.sub(r"CAST\((.*?) AS DECIMAL\(12,2\)\)", r"ROUND(\1, 2)", sql, flags=re.S)
        sql = sql.replace("CROSS JOIN", "CROSS JOIN")
        stmts = [s.strip() for s in sql.split(";") if s.strip()]
        res = None
        for s in stmts:
            if s.upper().startswith(("USE ", "CREATE DATABASE")):
                continue
            cur = db.execute(s)
            if cur.description:
                res = (cur.description, cur.fetchall())
        print(f"[{b['id']}] {b['title']}")
        if "out" in b["flags"] and res:
            with open(OUT / f"{b['stem']}.csv", "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh, lineterminator="\n")
                w.writerow([d[0] for d in res[0]])
                for row in res[1]:
                    w.writerow([fmt(v) for v in row])
    (OUT / "_meta.json").write_text(json.dumps({"engine": "preview",
        "hive_version": "NOT RUN - SQLite preview", "generated":
        datetime.datetime.now().isoformat(timespec="seconds")}, indent=1))
    print("Preview outputs written to", OUT)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--engine", choices=["hive", "preview"], default="hive")
    p.add_argument("--container", default="hive4")
    p.add_argument("--jdbc-url", default="jdbc:hive2://localhost:10000/default")
    p.add_argument("--beeline-cmd", default=None,
                   help='use a local beeline instead of docker, e.g. "beeline"')
    a = p.parse_args()
    blocks = parse_blocks(HQL)
    (run_hive if a.engine == "hive" else run_preview)(blocks, a)
