import numpy as np, pandas as pd, explore as ex
days=ex.load(); b5=pd.read_parquet("data/b5_full.parquet"); orig=ex.signals
rows=[]
for dd in days:
    w=dd["win"]; ts=w.index
    for s in (1,-1):
        m,vol=ex.b2._view(w,s)
        for j in range(dd["j0"],len(w)-1):
            r=orig("dd_strong",m,vol,j,dd["j0"],dict(either=0,poc=0),dict(k=5,z=0.5))
            if not r: continue
            e=m["c"][j]; stop=r[0]-.5; risk=e-stop
            if risk<8 or risk>120: continue
            out=None
            for x in range(j+1,len(w)):
                if m["l"][x]<=stop: out=-1;break
                if m["h"][x]>=e+2*risk: out=2;break
            if out is None: out=(m["c"][-1]-e)/risk
            pco=b5.loc[ts[j],"pco"]*s; pclv=b5.loc[ts[j],"pclv"]*s
            rows.append(dict(out=out-0.5/risk,pco=pco,pclv=pclv,z=m["d"][j]/m["s"][j],lw=(min(m["o"][j],m["c"][j])-m["l"][j])/(m["h"][j]-m["l"][j]),body=(m["c"][j]-m["o"][j])/(m["h"][j]-m["l"][j]),risk=risk))
d=pd.DataFrame(rows); print("signals",len(d),"avg",d.out.mean().round(3))
d["agree"]=d.pco>0; print("proxy agrees (1m sum>0):",d.groupby("agree").out.agg(["count","mean"]).round(3).to_string())
for c in ("z","lw","body","risk"):
    d["q"]=pd.qcut(d[c],3,labels=["lo","mid","hi"]); print(c,d.groupby("q",observed=True).out.agg(["count","mean"]).round(3).T.to_string())
