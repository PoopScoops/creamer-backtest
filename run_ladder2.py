import glob, pandas as pd, numpy as np, backtest2 as b2
bars=pd.read_parquet("data/bars5m.parquet"); m1=pd.read_parquet("data/ohlcv1m.parquet")
on=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("data/days/*_on1m.parquet"))])
days=b2.build_days(bars,m1,on,b2.P2())
def st(t):
    if len(t)==0: return "n=0"
    r=t.r_net; g=r[r>0].sum(); l=-r[r<0].sum()
    return f"n={len(t)} win={(r>0).mean():.2f} avgR={r.mean():.3f} PF={g/l if l>0 else float('inf'):.2f} sumR={r.sum():.1f} /day={len(t)/len(days):.2f}"
for name,kw in [("base",{}),("no_discount",dict(require_discount=False)),
                ("zz60",dict(zz_pts=60)),("zz60+no_discount",dict(zz_pts=60,require_discount=False)),
                ("no_discount, fib via overnight",dict(require_discount=False,swing_mode="overnight",zz_pts=40))]:
    t=b2.run_config(days,b2.P2(**kw)); print(name,"|",st(t),"|",{k:v for k,v in b2.FUN.items() if k!='days_tradable'})
