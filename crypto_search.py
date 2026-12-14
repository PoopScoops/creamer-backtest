import glob, itertools, sys, numpy as np, pandas as pd, explore as ex
fs=sorted(glob.glob("data/crypto/BTCUSDT_*_bars.parquet")); b=pd.concat([pd.read_parquet(f) for f in fs]).sort_index(); b=b[~b.index.duplicated()]
b.index=b.index.tz_convert("America/New_York"); b=b.dropna(subset=["close"])
b["dstd"]=b["delta"].pow(2).rolling(78,min_periods=30).mean().pow(0.5).shift(1)
print("bars",len(b),b.index.min(),b.index.max(),flush=True)
def blocks(lo,hi,us_only):
    D=[]; bb=b[(b.index>=lo)&(b.index<hi)]
    for d,g in bb.groupby(bb.index.date):
        t=(g.index.hour*60+g.index.minute).values
        starts=[570] if us_only else [(570+90*m)%1440 for m in range(16)]
        for st in starts:
            sel=g[(t>=st)&(t<st+90)] if st+90<=1440 else None
            if sel is None or len(sel)<17: continue
            w=sel.copy(); ref=w["open"].iloc[0]
            for c in ("open","high","low","close","poc"): w[c]=(w[c]/ref-1)*1e4
            w["poc"]=w["poc"].fillna((w.high+w.low)/2)
            D.append(dict(date=d,win=w,j0=0,regime="sideways",prior=dict(val=0,vah=0,poc=0,high=0,low=0),on=dict(val=0,vah=0,poc=0,high=0,low=0)))
    return D
DEV=("2023-01-01","2025-01-01"); TEST=("2025-01-01","2026-01-01")
tz="America/New_York"; ts=lambda s:pd.Timestamp(s,tz=tz)
RISK=dict(minrisk=5,maxrisk=80,vol_min=0)
rows=[]
for us_only in (True,False):
    Dd=blocks(ts(DEV[0]),ts(DEV[1]),us_only); Dt=blocks(ts(TEST[0]),ts(TEST[1]),us_only); print("us_only",us_only,"dev blocks",len(Dd),"test blocks",len(Dt),flush=True)
    for fam,k,z,rr in itertools.product(("dd_strong","mom","absorb2"),(3,5,8),(0.5,1.0),(1.0,2.0,3.0)):
        row=dict(us_only=us_only,fam=fam,k=k,z=z,rr=rr)
        for nm,D in (("dev",Dd),("test",Dt)):
            for cost in (0.0,3.0):
                t=ex.run(D,fam,dict(k=k,z=z,**RISK),rr,False,cost=cost); s=ex.st(t,len(D)); row[f"{nm}_c{int(cost)}_n"]=s["n"]; row[f"{nm}_c{int(cost)}_avgR"]=s["avgR"]
        rows.append(row); 
    pd.DataFrame(rows).to_csv("crypto_search_grid.csv",index=False); print("saved",len(rows),flush=True)
