import numpy as np, pandas as pd, explore as ex
days=ex.load(); nd=len(days)
def rep(tag,t,n=nd):
    s=ex.st(t,n); print(f"{tag:38s}",s)
base=dict(k=6)
print("== neighbors of k (rr 2, no BE, both) ==")
for k in (3,4,5,6,7,8,10,12): rep(f"k={k}",ex.run(days,"delta_div",dict(k=k),2.0,False))
print("== rr / risk bounds, k=6 ==")
for rr in (1,1.5,2,3): rep(f"rr={rr}",ex.run(days,"delta_div",base,rr,False))
for mr,xr in ((8,120),(15,120),(8,60),(20,80)): rep(f"risk {mr}-{xr}",ex.run(days,"delta_div",dict(k=6,minrisk=mr,maxrisk=xr),2.0,False))
print("== volume filter ==")
for v in (0,20000,30000,40000): rep(f"vol_min={v}",ex.run(days,"delta_div",dict(k=6,vol_min=v),2.0,False))
t=ex.run(days,"delta_div",base,2.0,False)
print("== side =="); 
for s in (1,-1): rep(f"side={s}",t[t.side==s])
t["m"]=pd.to_datetime(t.date).dt.to_period("M")
print("== by month =="); print(t.groupby("m").r.agg(["count","mean","sum"]).round(2).to_string())
print("== cost sensitivity (extra pts per trade) ==")
for extra in (0,0.5,1.0,2.0):
    r=t.r-extra/t.risk; print(f"extra cost {extra}: avgR {r.mean():.3f} sumR {r.sum():.1f}")
print("== bootstrap avgR (days resampled) ==")
g=t.groupby("date").r.sum(); rng=np.random.default_rng(1)
allD=np.array([d["date"] for d in days]); byd=g.reindex(allD).fillna(0).values
bs=[byd[rng.integers(0,nd,nd)].sum()/len(t) for _ in range(5000)]
print("avgR per trade 95% CI approx:",np.percentile(bs,[2.5,50,97.5]).round(3), " trades",len(t))
print("== risk pts distribution =="); print(t.risk.describe().round(1).to_string())
print("== shuffle-null: random long entries same timing? skip; random-direction null ==")
