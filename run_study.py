"""Run the locked-parameter study. Rungs were declared BEFORE looking at results:
rung 1 = strict defaults (the primary result); rungs 2-4 successively drop one gate so we can see
where trades disappear. All rungs are reported; none is picked after the fact."""
import json
import sys
from dataclasses import replace

import numpy as np
import pandas as pd

import backtest as bt
from backtest import Params, run_backtest, stats

bars = pd.read_parquet("data/bars5m.parquet")
m1 = pd.read_parquet("data/ohlcv1m.parquet")

# ---- data sanity
b = bars.copy()
b.index = pd.to_datetime(b.index)
days = pd.Series(b.index.tz_convert(bt.ET).date).value_counts().sort_index()
print(f"5m bars: {len(b)} over {len(days)} days; bars/day min {days.min()} median {int(days.median())} max {days.max()}")
print(f"date range {days.index[0]} -> {days.index[-1]}")
print("delta share of volume (|delta|/volume) median:", round(float((b.delta.abs() / b.volume).median()), 3))
print("price range:", b.low.min(), b.high.max())
m = m1.copy()
md = pd.to_datetime(m["ts_event"], utc=True).dt.tz_convert(bt.ET).dt.date.value_counts()
print(f"1m: {len(m)} rows over {len(md)} days; median/day {int(md.median())}")

P0 = Params()
rungs = [
    ("1 strict (locked defaults)", P0),
    ("2 drop outside-value gate", replace(P0, require_outside_value=False)),
    ("3 also drop POC-extreme gate", replace(P0, require_outside_value=False, poc_third=False)),
    ("4 also drop Fib zone gate", replace(P0, require_outside_value=False, poc_third=False, require_fib=False)),
]
res = {}
for name, p in rungs:
    tr = run_backtest(None, p, ohlcv1m=m1, bars=bars)
    st = stats(tr)
    res[name] = (tr, st, dict(bt.FUNNEL))
    print("\n==", name)
    print(json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in st.items()}))
    print("funnel:", dict(bt.FUNNEL))
    if len(tr):
        mid = tr["date"].sort_values().iloc[len(tr) // 2]
        for lab, sub in (("first half", tr[tr["date"] < mid]), ("second half", tr[tr["date"] >= mid])):
            s = stats(sub)
            if s["n"]:
                print(f"  {lab}: n={s['n']} win={s['win_rate']:.2f} avgR={s['avg_r']:.2f} PF={s['profit_factor']:.2f}")
        print("  by side:", tr.groupby("side")["r_net"].agg(["count", "mean"]).round(2).to_dict("index"))
        print("  exits:", tr["reason"].value_counts().to_dict())
    tr.to_csv(f"trades_rung{name[0]}.csv", index=False)
