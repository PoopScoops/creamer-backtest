"""Hybrid Databento pull under a HARD dollar budget, saving every day to disk as it goes.

Per weekday:  MNQ trades 09:30-11:00 ET -> reduced immediately to 5m footprint bars (raw ticks are NOT kept)
              MNQ ohlcv-1m 09:30-16:00 ET (cheap; approximates prior-session value area)

Budget logic (all in estimated dollars from metadata.get_cost, which is free):
  new-spend cap = --total-limit - --reserve - --already-spent
Days are taken newest-first until the next day would exceed that cap. Each day is written to
<outdir>/days/<date>.parquet immediately and appended to <outdir>/ledger.csv, so a crash loses nothing
and a rerun skips days already on disk (their cost is counted against the cap via the ledger).

Usage:
  export DATABENTO_API_KEY=...
  python fetch_hybrid.py --start 2025-09-01 --end 2026-12-11 --already-spent 52.79 --dry-run
  python fetch_hybrid.py --start 2025-09-01 --end 2026-12-11 --already-spent 52.79
Then:  python fetch_hybrid.py --merge   (builds bars + 1m parquet files from the per-day files)
"""
import argparse
import glob
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from backtest import Params, make_bars_raw, normalize_trades  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--start")
ap.add_argument("--end")
ap.add_argument("--total-limit", type=float, default=125.0)
ap.add_argument("--reserve", type=float, default=5.0)
ap.add_argument("--already-spent", type=float, default=0.0)
ap.add_argument("--outdir", default="data")
ap.add_argument("--dry-run", action="store_true")
ap.add_argument("--merge", action="store_true")
a = ap.parse_args()
days_dir = os.path.join(a.outdir, "days")

if a.merge:
    bars, m1 = [], []
    for f in sorted(glob.glob(os.path.join(days_dir, "*_bars.parquet"))):
        bars.append(pd.read_parquet(f))
    for f in sorted(glob.glob(os.path.join(days_dir, "*_1m.parquet"))):
        m1.append(pd.read_parquet(f))
    pd.concat(bars).sort_index().to_parquet(os.path.join(a.outdir, "bars5m.parquet"))
    pd.concat(m1).to_parquet(os.path.join(a.outdir, "ohlcv1m.parquet"))
    print("merged", len(bars), "days")
    raise SystemExit

import databento as db  # noqa: E402

client = db.Historical(os.environ["DATABENTO_API_KEY"])
base = dict(dataset="GLBX.MDP3", symbols="MNQ.v.0", stype_in="continuous")
JOBS = (("trades", "09:30", "11:00"), ("ohlcv-1m", "09:30", "16:00"))
os.makedirs(days_dir, exist_ok=True)
ledger = os.path.join(a.outdir, "ledger.csv")


def utc(d, hm):
    return pd.Timestamp(f"{d.date()} {hm}", tz="America/New_York").tz_convert("UTC").isoformat()


def price_day(d):
    return d, sum(float(client.metadata.get_cost(schema=s, start=utc(d, x), end=utc(d, y), **base))
                  for s, x, y in JOBS)


days = pd.bdate_range(a.start, a.end)
with ThreadPoolExecutor(8) as ex:
    costs = dict(ex.map(price_day, days))

done = {pd.Timestamp(os.path.basename(f)[:10]) for f in glob.glob(os.path.join(days_dir, "*_bars.parquet"))}
spent_prior = a.already_spent + sum(costs[d] for d in done if d in costs)
cap = a.total_limit - a.reserve - spent_prior
chosen, running = [], 0.0
for d in sorted(costs, reverse=True):
    if d in done:
        continue
    if running + costs[d] > cap:
        break
    chosen.append(d)
    running += costs[d]
print(f"Already spent (incl. on-disk days): ${spent_prior:.2f}; new-spend cap: ${cap:.2f}")
print(f"New days to pull: {len(chosen)}, est ${running:.2f}, "
      f"{min(chosen).date() if chosen else None} -> {max(chosen).date() if chosen else None}")
print(f"Projected total spend: ${spent_prior + running:.2f} of ${a.total_limit:.2f}")
if a.dry_run or not chosen:
    raise SystemExit

p = Params()
spent_new = 0.0
for d in chosen:                       # newest first
    if spent_new + costs[d] > cap:
        print("cap reached, stopping")
        break
    day = str(d.date())
    t = client.timeseries.get_range(schema="trades", start=utc(d, "09:30"), end=utc(d, "11:00"), **base).to_df()
    m = client.timeseries.get_range(schema="ohlcv-1m", start=utc(d, "09:30"), end=utc(d, "16:00"), **base).to_df()
    spent_new += costs[d]
    with open(ledger, "a") as fh:
        fh.write(f"{day},{costs[d]:.4f}\n")
    if len(m):
        m.reset_index().to_parquet(os.path.join(days_dir, f"{day}_1m.parquet"))
    if len(t):
        make_bars_raw(normalize_trades(t.reset_index()), p).to_parquet(os.path.join(days_dir, f"{day}_bars.parquet"))
    print(day, f"new spend so far ${spent_new:.2f}", flush=True)
print(f"done. new spend est ${spent_new:.2f}; total est ${spent_prior + spent_new:.2f}")
