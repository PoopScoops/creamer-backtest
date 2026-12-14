import numpy as np, pandas as pd, explore as ex
days=ex.load(); nd=len(days)
orig=ex.signals; log={}
def f(fam,m,vol,j,j0,ctx,q):
    r=orig(fam,m,vol,j,j0,ctx,q)
    if r: log[(id(m["c"]),j)]=dict(z=m["d"][j]/m["s"][j],rngp=(m["h"][j]-m["l"][j]),lw=(min(m["o"][j],m["c"][j])-m["l"][j])/max(m["h"][j]-m["l"][j],1e-9),vz=vol[j])
    return r
ex.signals=f
# need per-trade features: re-run storing entry features through day loop is awkward; replicate quickly
rows=[]
for dd in days:
    for s in (1,-1):
        m,vol=ex.b2._view(dd["win"],s); pr,on=dd["prior"],dd["on"]
        ctx=dict(either=max(pr["val"],on["val"]) if s==1 else -min(pr["vah"],on["vah"]),poc=pr["poc"] if s==1 else -pr["poc"])
        for j in range(dd["j0"],len(dd["win"])-1):
            r=orig("delta_div",m,vol,j,dd["j0"],ctx,dict(k=6))
            if not r: continue
            e=m["c"][j]; stop=r[0]-.5; risk=e-stop
            if risk<8 or risk>120: continue
            # forward outcome ignoring position mgmt: stop/target 2R
            out=None
            for x in range(j+1,len(dd["win"])):
                if m["l"][x]<=stop: out=-1;break
                if m["h"][x]>=e+2*risk: out=2;break
            if out is None: out=(m["c"][-1]-e)/risk
            rows.append(dict(date=dd["date"],s=s,j=j,z=m["d"][j]/m["s"][j],lw=(min(m["o"][j],m["c"][j])-m["l"][j])/(m["h"][j]-m["l"][j]),risk=risk,vol=vol[j],out=out-0.5/risk,hr=j-dd["j0"]))
d=pd.DataFrame(rows); print("signals (no position mgmt):",len(d),"avg",d.out.mean().round(3))
for c in ("z","lw","risk","vol","hr"):
    d["q"]=pd.qcut(d[c],4,duplicates="drop"); print(c); print(d.groupby("q",observed=True).out.agg(["count","mean"]).round(3).to_string())
