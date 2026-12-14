import numpy as np, pandas as pd, explore as ex, backtest2 as b2
days=ex.load(); nd=len(days)
orig=ex.signals
def sig_with(extra):
    def f(fam,m,vol,j,j0,ctx,q):
        r=orig(fam,m,vol,j,j0,ctx,q)
        if r is None: return None
        o,h,l,c=m["o"],m["h"],m["l"],m["c"]
        if extra=="below_value" and not l[j]<ctx["either"]: return None
        if extra=="below_poc" and not c[j]<ctx["poc"]: return None
        if extra=="pullback_from_high": # at least X pts below session-so-far high (discount in-session)
            hi=np.max(h[j0:j+1]) if j>j0 else h[j]
            if hi-l[j]<q.get("pb",40): return None
        if extra=="first60" and j>j0+11: return None
        if extra=="after_15" and j<j0+3: return None
        return r
    return f
res={}
for e in ("none","below_value","below_poc","pullback_from_high","first60","after_15"):
    ex.signals=sig_with(e); 
    for reg in ("off","on"):
        t=ex.run(days,"delta_div",dict(k=6,pb=40),2.0,False,"both",reg)
        k=int(nd*.6); d=t[t.date.isin([x["date"] for x in days[:k]])]; te=t[~t.index.isin(d.index)]
        print(f"{e:20s} reg={reg:3s}",ex.st(t,nd),"| dev",ex.st(d,k)["avgR"],"test",ex.st(te,nd-k)["avgR"])
