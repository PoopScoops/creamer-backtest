import glob, numpy as np, pandas as pd, backtest as bt1
ET=bt1.ET
m1=bt1.normalize_ohlcv(pd.read_parquet("data/ohlcv1m.parquet"))
tod=m1["ts"].dt.strftime("%H:%M"); m1=m1[(tod>="09:30")&(tod<"16:00")].copy()
rng=(m1.high-m1.low).replace(0,np.nan)
m1["clv"]=((2*m1.close-m1.high-m1.low)/rng).fillna(0)      # close-location value -1..1
m1["pd_clv"]=m1.volume*m1.clv
m1["pd_co"]=m1.volume*np.sign(m1.close-m1.open)
g=m1.groupby(m1.ts.dt.floor("5min"))
b5=g.agg(open=("open","first"),high=("high","max"),low=("low","min"),close=("close","last"),volume=("volume","sum"),
         pclv=("pd_clv","sum"),pco=("pd_co","sum"))
b5["date"]=b5.index.date
true=pd.read_parquet("data/bars5m.parquet")[["delta"]]
j=b5.join(true,how="inner")
print("bars w/ true delta:",len(j))
for c in ("pclv","pco"):
    print(c,"corr with true delta: %.3f"%j[c].corr(j.delta),"| sign agree %.3f"%(np.sign(j[c])==np.sign(j.delta)).mean())
# also 5m bar level clv*volume
b5["bclv"]=b5.volume*((2*b5.close-b5.high-b5.low)/(b5.high-b5.low).replace(0,np.nan)).fillna(0)
j=b5.join(true,how="inner"); print("bar-level clv*vol corr %.3f"%j.bclv.corr(j.delta))
b5.to_parquet("data/b5_full.parquet")
