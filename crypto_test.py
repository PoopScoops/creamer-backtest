import glob, sys, numpy as np, pandas as pd, explore as ex
sym=sys.argv[1] if len(sys.argv)>1 else "BTCUSDT"
fs=sorted(glob.glob(f"data/crypto/{sym}_*_bars.parquet")); b=pd.concat([pd.read_parquet(f) for f in fs]).sort_index(); b=b[~b.index.duplicated()]
b.index=b.index.tz_convert("America/New_York")
b=b.asfreq("5min")  # keep gaps visible
full=b.copy(); full=full.dropna(subset=["close"])
full["dstd"]=full["delta"].pow(2).rolling(78,min_periods=30).mean().pow(0.5).shift(1)
print(sym,"days",len(fs),"bars",len(full),full.index.min(),full.index.max())
def pseudo(start,end,scale="bps"):
    D=[]
    for d,g in full.groupby(full.index.date):
        t=g.index.strftime("%H:%M"); i0=int(np.searchsorted(t,start)); i1=int(np.searchsorted(t,end))
        if i1-i0<14: continue
        w=g.iloc[:i1].copy(); ref=w["open"].iloc[i0]
        for c in ("open","high","low","close","poc"): w[c]=(w[c]/ref-1)*1e4     # bps relative to window open
        w["poc"]=w["poc"].fillna((w.high+w.low)/2)
        D.append(dict(date=d,win=w,j0=i0,regime="sideways",prior=dict(val=0,vah=0,poc=0,high=0,low=0),on=dict(val=0,vah=0,poc=0,high=0,low=0)))
    return D
RISK=dict(minrisk=5,maxrisk=80,vol_min=0)   # bps; pre-declared (MNQ avg risk ~19bps)
def run(D,Q,rr=2.0,cost=0.5,**kw):
    return ex.run(D,"dd_strong",dict(Q,**RISK),rr,False,cost=cost,**kw)
def line(tag,D,Q,rr=2.0,cost=0.5):
    t=run(D,Q,rr,cost); s=ex.st(t,len(D)); print(f"{tag:44s} n={s['n']:4d} win={s['win']} avgR={s['avgR']} PF={s['PF']} sumR={s['sumR']} /day={s['perday']}"); return t
if __name__=="__main__":
    for name,(a,bq) in {"US open 09:30-11:00 ET (declared primary)":("09:30","11:00"),"Asia 20:00-21:30":("20:00","21:30"),"Europe 03:00-04:30":("03:00","04:30"),"mid 13:00-14:30":("13:00","14:30")}.items():
        D=pseudo(a,bq); print("==",name,"days",len(D))
        for Q in (dict(k=5,z=0.5),dict(k=4,z=0.5),dict(k=6,z=0.5),dict(k=5,z=0.25),dict(k=5,z=0.75)):
            for cost,tag in ((0.0,"gross"),(6.0,"cost 6bp")): line(f"{Q} {tag}",D,Q,2.0,cost)
