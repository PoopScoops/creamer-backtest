import numpy as np, pandas as pd, glob, explore as ex, backtest2 as b2
bars=pd.read_parquet("data/bars5m.parquet"); m1=pd.read_parquet("data/ohlcv1m.parquet")
on=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("data/days/*_on1m.parquet"))])
Q=dict(k=5,z=0.5)
for w in (30,40,78,120,200):
    D=b2.build_days(bars,m1,on,b2.P2(delta_window=w)); t=ex.run(D,"dd_strong",Q,2.0,False); print("delta RMS window",w,ex.st(t,len(D)))
D=b2.build_days(bars,m1,on,b2.P2())
t=ex.run(D,"dd_strong",Q,2.0,False,nextopen=True); print("enter next bar open:",ex.st(t,len(D)))
t=ex.run(D,"dd_strong",Q,3.0,False,nextopen=True); print("enter next open rr3:",ex.st(t,len(D)))
base=ex.run(D,"dd_strong",Q,2.0,False)
base["h"]=pd.to_datetime(base.date)  # time of day halves via entry index not stored; skip
print("avg risk pts",base.risk.mean().round(1),"median",base.risk.median().round(1))
