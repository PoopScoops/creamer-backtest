import numpy as np, explore as ex
days=ex.load(); nd=len(days)
orig=ex.signals
def mk(kind):
    def f(fam,m,vol,j,j0,ctx,q):
        o,h,l,c,d,poc,s=(m[k] for k in ("o","h","l","c","d","poc","s"))
        if vol[j]<20000 or np.isnan(s[j]): return None
        if kind=="any_bull": ok=c[j]>o[j] and d[j]>0
        elif kind=="bull_nodelta": ok=c[j]>o[j]
        elif kind=="newlow_bear": ok=l[j]<=np.min(l[max(j0,j-6):j]) and c[j]<o[j] and d[j]<0 if j-6>=j0 else False
        elif kind=="real": return orig(fam,m,vol,j,j0,ctx,q)
        else: ok=False
        return (l[j],None) if ok else None
    return f
for kind in ("real","any_bull","bull_nodelta","newlow_bear"):
    ex.signals=mk(kind)
    for rr in (2.0,):
        t=ex.run(days,"delta_div",dict(k=6),rr,False); print(f"{kind:14s} rr{rr}",ex.st(t,nd))
# direction-randomised null of the real signal: flip side
ex.signals=orig
import pandas as pd
t=ex.run(days,"delta_div",dict(k=6),2.0,False)
print("real signal trades by hour-bucket:")
