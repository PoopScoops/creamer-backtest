"""Valentini trailing variant: same entry (value migration + delta), no target, stop trails to prior bar's low (shorts: high) once price moves; exit 11:00."""
import numpy as np, pandas as pd, itertools
from valentini import b, dev
def run(k,z,cost=0.5):
    out=[]
    for dd,g in b.groupby("day"):
        o,h,l,c,v,d,p=(g[x].values for x in ["open","high","low","close","volume","delta","poc"]); N=len(g); j=k+1; busy=-1; t=0
        while j<N-1:
            if j<=busy or t>=3: j+=1; continue
            s=np.sqrt(np.mean(d[max(0,j-78):j]**2)) if j>=6 else np.nan
            if v[j]<20000 or np.isnan(s): j+=1; continue
            up=c[j]>o[j] and d[j]>=z*s and all(p[j-i]>p[j-i-1] for i in range(k))
            dn=c[j]<o[j] and d[j]<=-z*s and all(p[j-i]<p[j-i-1] for i in range(k))
            if not(up or dn): j+=1; continue
            sg=1 if up else -1; e=c[j]; st=l[j]-.5 if sg==1 else h[j]+.5; risk=(e-st)*sg
            if not(8<=risk<=120): j+=1; continue
            x=None; m=j+1
            while m<N:
                if (sg==1 and l[m]<=st) or (sg==-1 and h[m]>=st): x=st; break
                st=max(st,l[m]-.5) if sg==1 else min(st,h[m]+.5); m+=1
            if x is None: x=c[N-1]; m=N-1
            out.append((dd,((x-e)*sg-cost)/risk)); t+=1; busy=m; j=m+1
    return pd.DataFrame(out,columns=["day","R"])
for k,z in itertools.product([1,2,3],[0,.5,1]):
    df=run(k,z); a=df[df.day.isin(dev)].R.mean(); t=df[~df.day.isin(dev)].R.mean()
    print(k,z,len(df),round(df.R.mean(),3),"dev",round(a,3),"test",round(t,3))
