"""Creamer two-candle continuation model (bar-level approx of raCTiS4RNno): candle i = strong aggression (delta>=z*rms, close in top (1-cf) of range, vol>=20k);
candle j = opens, pulls back into i's body (low <= i.low + depth*(range)), does not break i's low, closes bullish -> enter at j close, stop below i low, target rr. Shorts mirrored."""
import numpy as np, pandas as pd, itertools
b=pd.read_parquet("data/bars5m.parquet"); b["day"]=b.index.date
days=sorted(b.day.unique()); dev=set(days[:int(len(days)*.6)])
def run(z,cf,depth,rr,cost=0.5,maxt=3):
    out=[]
    for dd,g in b.groupby("day"):
        o,h,l,c,v,d=(g[k].values for k in ["open","high","low","close","volume","delta"]); N=len(g); t=0; busy=-1; j=7
        while j<N-1:
            if j<=busy or t>=maxt: j+=1; continue
            i=j-1; s=np.sqrt(np.mean(d[max(0,i-78):i]**2))
            rg=h[i]-l[i]
            if rg<=0 or v[i]<20000: j+=1; continue
            side=0
            if c[i]>o[i] and d[i]>=z*s and c[i]>=l[i]+cf*rg and l[j]<=l[i]+depth*rg and l[j]>l[i] and c[j]>o[j]: side=1
            elif c[i]<o[i] and d[i]<=-z*s and c[i]<=h[i]-cf*rg and h[j]>=h[i]-depth*rg and h[j]<h[i] and c[j]<o[j]: side=-1
            if not side: j+=1; continue
            e=c[j]; st=(l[i]-.5) if side==1 else (h[i]+.5); risk=(e-st)*side
            if not(8<=risk<=120): j+=1; continue
            tg=e+side*rr*risk; k=j+1; res=None
            while k<N:
                if (side==1 and l[k]<=st) or (side==-1 and h[k]>=st): res=-risk; break
                if (side==1 and h[k]>=tg) or (side==-1 and l[k]<=tg): res=rr*risk; break
                k+=1
            if res is None: res=(c[N-1]-e)*side; k=N-1
            out.append((dd,(res-cost)/risk)); t+=1; busy=k; j=k+1
    return pd.DataFrame(out,columns=["day","R"])
rows=[]
for z,cf,dp,rr in itertools.product([.5,1,1.5],[.6,.75],[.5,.75],[1,2,3]):
    df=run(z,cf,dp,rr); a=df[df.day.isin(dev)].R; t=df[~df.day.isin(dev)].R
    rows.append((z,cf,dp,rr,len(df),df.R.mean() if len(df) else 0,a.mean() if len(a) else 0,t.mean() if len(t) else 0,len(t)))
r=pd.DataFrame(rows,columns="z cf depth rr n avgR dev test ntest".split()); r.to_csv("cont2_grid.csv",index=False)
print(r.round(3).to_string()); print("configs",len(r),"dev>0",(r.dev>0).mean().round(2),"test>0",(r.test>0).mean().round(2),"both>0",((r.dev>0)&(r.test>0)).mean().round(2),"best avgR",r.avgR.max().round(3))
