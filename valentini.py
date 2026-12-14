"""Valentini 'machine gun' approximation (his own description, IQCapital HUYBdYnXUNc):
value migrates per candle (POC higher than prior bar) + buyer delta + bullish candle -> long, stop below candle value/low, 1:1.
Mirror for shorts. Bar-level approximation, MNQ 5m, 09:30-11:00 ET. Cost 0.5pt."""
import numpy as np, pandas as pd, itertools, sys
b=pd.read_parquet("data/bars5m.parquet"); b["day"]=b.index.date
days=sorted(b.day.unique()); n=len(days); dev=set(days[:int(n*.6)])
def run(q, cost=0.5):
    out=[]
    for dd,g in b.groupby("day"):
        o,h,l,c,v,d,p=(g[k].values for k in ["open","high","low","close","volume","delta","poc"])
        N=len(g); 
        for sgn in (1,-1):
            pass
        t=0; losses=0; j=q["k"]+1; busy=-1
        while j<N-1:
            if j<=busy or t>=q["maxt"] or losses>=q["maxl"]: j+=1; continue
            hist=d[max(0,j-78):j]; s=np.sqrt(np.mean(hist**2)) if j>=6 else np.nan
            side=0
            if v[j]>=20000 and not np.isnan(s):
                up=c[j]>o[j] and d[j]>=q["z"]*s and all(p[j-i]>p[j-i-1] for i in range(q["k"]))
                dn=c[j]<o[j] and d[j]<=-q["z"]*s and all(p[j-i]<p[j-i-1] for i in range(q["k"]))
                side=1 if up else (-1 if dn else 0)
            if side==0: j+=1; continue
            e=c[j]
            stop=(l[j]-0.5) if side==1 else (h[j]+0.5)
            if q["stop"]=="poc": stop=(p[j]-0.5*(c[j]-p[j])*0 - q["pd"]) if side==1 else (p[j]+q["pd"])
            risk=(e-stop)*side
            if not(8<=risk<=120): j+=1; continue
            tgt=e+side*q["rr"]*risk; res=None; k=j+1
            while k<N:
                hit_s=(l[k]<=stop) if side==1 else (h[k]>=stop)
                hit_t=(h[k]>=tgt) if side==1 else (l[k]<=tgt)
                if hit_s: res=-risk; break
                if hit_t: res=q["rr"]*risk; break
                k+=1
            if res is None: res=(c[N-1]-e)*side; k=N-1
            R=(res-cost)/risk; out.append((dd,R,side)); t+=1; losses+= R<0; busy=k; j=k+1
    return pd.DataFrame(out,columns=["day","R","side"])
def summ(df):
    if len(df)==0: return "n=0"
    w=df.R[df.R>0].sum(); l=-df.R[df.R<0].sum()
    return f"n={len(df)} win={np.mean(df.R>0):.0%} avgR={df.R.mean():+.3f} PF={w/l if l else 9:.2f}"
if __name__=="__main__":
    rows=[]
    for k,z,rr,st,maxt in itertools.product([1,2,3],[0,.5,1],[1,2],["low","poc"],[3,8]):
        q=dict(k=k,z=z,rr=rr,stop=st,pd=12,maxt=maxt,maxl=3)
        df=run(q); d1=df[df.day.isin(dev)]; d2=df[~df.day.isin(dev)]
        rows.append((k,z,rr,st,maxt,len(df),df.R.mean() if len(df) else 0,d1.R.mean() if len(d1) else 0,d2.R.mean() if len(d2) else 0,len(d2)))
    r=pd.DataFrame(rows,columns="k z rr stop maxt n avgR dev test ntest".split())
    r.to_csv("valentini_grid.csv",index=False)
    print(r.to_string()); print("configs",len(r),"dev>0",(r.dev>0).mean(),"test>0",(r.test>0).mean(),"both>0",((r.dev>0)&(r.test>0)).mean())
