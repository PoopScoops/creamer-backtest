import numpy as np, pandas as pd, glob
from math import erf
import explore as ex, backtest2 as b2
bars=pd.read_parquet("data/bars5m.parquet"); m1=pd.read_parquet("data/ohlcv1m.parquet")
on=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("data/days/*_on1m.parquet"))])
m=m1.copy(); m["t"]=pd.to_datetime(m.ts_event,utc=True).dt.tz_convert("America/New_York"); m=m.set_index("t").sort_index(); m["day"]=m.index.date
Phi=np.vectorize(lambda x:0.5*(1+erf(x/2**.5)))
ret=m.close-m.open; sig=ret.groupby(m.day).transform("std")
m["bvc"]=m.volume*(2*Phi(ret/sig)-1)
est=m.bvc.resample("5min",label="left",closed="left").sum()
for name,dl in [("true",bars.delta),("bvc",est.reindex(bars.index).fillna(0))]:
    bb=bars.copy(); bb["delta"]=dl.values
    days=b2.build_days(bb,m1,on,b2.P2()); k=int(len(days)*.6); dev,test=days[:k],days[k:]
    for kk,z,rr in [(5,.5,2),(5,.5,3),(4,.5,2),(6,.5,2),(5,.25,2),(5,1,2)]:
        q=dict(k=kk,z=z); a=ex.run(days,"dd_strong",q,rr,False); d=ex.run(dev,"dd_strong",q,rr,False); t=ex.run(test,"dd_strong",q,rr,False)
        print(name,kk,z,rr,"all",ex.st(a,len(days))["n"],ex.st(a,len(days))["avgR"],"dev",ex.st(d,len(dev))["avgR"],"test",ex.st(t,len(test))["avgR"],ex.st(t,len(test))["n"])
