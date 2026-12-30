#!/usr/bin/env python3
"""One command: start Hive in Docker, run the .hql, export results, draw charts, build the PDF.
Name: VINOD VINCENT   Roll No: 2026EMAI10072
Usage (from the project folder):   python scripts/run_all.py
Needs: Docker Desktop running, Python 3 with pandas, matplotlib, reportlab, pillow.
Lab cluster instead of Docker:  python scripts/run_hive.py --engine hive --beeline-cmd beeline --jdbc-url jdbc:hive2://<host>:10000/default
"""
import subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
C = "hive4"
def run(cmd, check=True):
    print("$", " ".join(cmd)); return subprocess.run(cmd, check=check)
def out(cmd): return subprocess.run(cmd, capture_output=True, text=True)

if out(["docker", "version"]).returncode:
    sys.exit("Docker is not running. Start Docker Desktop and try again.")
names = out(["docker", "ps", "-a", "--format", "{{.Names}}"]).stdout.split()
if C not in names:
    run(["docker", "run", "-d", "-p", "10000:10000", "-p", "10002:10002", "--env", "SERVICE_NAME=hiveserver2", "--name", C, "apache/hive:4.0.0"])
else:
    run(["docker", "start", C], check=False)
print("Waiting for HiveServer2 (first start takes 1-3 minutes)...")
for i in range(60):
    r = out(["docker", "exec", C, "beeline", "-u", "jdbc:hive2://localhost:10000/", "-e", "select 1;"])
    if r.returncode == 0: print("Hive is ready."); break
    time.sleep(10)
else:
    sys.exit("HiveServer2 did not become ready. Run: docker logs " + C)
py = sys.executable
run([py, str(ROOT / "scripts" / "run_hive.py"), "--engine", "hive", "--container", C])
run([py, str(ROOT / "viz" / "make_charts.py")])
run([py, str(ROOT / "scripts" / "build_report.py")])
print("\nAll done. Report: report/analysis_report.pdf   Outputs: outputs/   Charts: viz/charts/")
