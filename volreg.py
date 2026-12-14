import numpy as np, pandas as pd, explore as ex
days=ex.load(); nd=len(days)
info=pd.DataFrame([dict(date=d["date"],prng=d["prior"]["high"]-d["prior"]["low"],orng=d["on"]["high"]-d["on"]["low"],
     gap=abs(d["win"].iloc[d["j0"]].open-d["prior"]["poc"])) for d in days]).set_index("date")
info["prng_pct"]=info.prng.rank(pct=True); info["orng_pct"]=info.orng.rank(pct=True)
for fam,q,rr in (("delta_div",dict(k=6),2.0),("delta_div",dict(k=5),2.0)):
    t=ex.run(days,fam,q,rr,False); t=t.join(info,on="date")
    for c in ("prng","orng","gap"):
        t["b"]=pd.qcut(t[c],3,labels=["low","mid","high"]); print(fam,q,c); print(t.groupby("b",observed=True).r.agg(["count","mean"]).round(3).T.to_string())
