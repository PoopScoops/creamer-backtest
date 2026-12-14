import itertools, numpy as np, pandas as pd, explore as ex
days=ex.load(); nd=len(days); pos={d["date"]:i for i,d in enumerate(days)}; cuts=np.array_split(np.arange(nd),4)
Q=dict(k=5,z=0.5)
t=ex.run(days,"dd_strong",Q,2.0,False); t["i"]=t.date.map(pos); t["m"]=pd.to_datetime(t.date).dt.to_period("M")
print("CORE k5 z.5 rr2:",ex.st(t,nd))
print("quarters:",[(int(((t.i>=c[0])&(t.i<=c[-1])).sum()),round(t[(t.i>=c[0])&(t.i<=c[-1])].r.mean(),2)) for c in cuts])
print("months:",t.groupby("m").r.agg(["count","mean"]).round(2).T.to_string())
print("sides:",{s:(len(x),round(x.r.mean(),2)) for s,x in t.groupby("side")})
for extra in (0,1,2,4): r=t.r-extra/t.risk; print(f"extra cost {extra}pt: avgR {r.mean():.3f} PF {r[r>0].sum()/-r[r<0].sum():.2f}")
# day-level bootstrap
byd=t.groupby("date").r.sum().reindex([d["date"] for d in days]).fillna(0).values; rng=np.random.default_rng(7)
bs=[byd[rng.integers(0,nd,nd)].sum()/len(t) for _ in range(10000)]; print("bootstrap avgR/trade 95% CI",np.percentile(bs,[2.5,50,97.5]).round(3),"P(<=0)=",np.mean(np.array(bs)<=0).round(4))
# nulls: same filters but bearish-signal mirrored (long on bearish strong-delta new-high bar => i.e. wrong-way), and random-entry null with same stop logic
orig=ex.signals
def null_sig(kind):
    def f(fam,m,vol,j,j0,ctx,q):
        o,h,l,c,d,poc,s=(m[k] for k in ("o","h","l","c","d","poc","s"))
        if vol[j]<20000 or np.isnan(s[j]) or j-q["k"]<j0: return None
        if kind=="wrongway":  # strong SELL delta bar closing down at new LOW -> go long anyway (continuation-as-reversal test)
            ok=c[j]<o[j] and d[j]<=-q["z"]*s[j] and l[j]<=np.min(l[max(j0,j-q["k"]):j])
        elif kind=="strong_nolow":  # strong buy delta bullish bar NOT at a new low
            ok=c[j]>o[j] and d[j]>=q["z"]*s[j] and l[j]>np.min(l[max(j0,j-q["k"]):j])
        return (l[j],None) if ok else None
    return f
for kind in ("wrongway","strong_nolow"):
    ex.signals=null_sig(kind); x=ex.run(days,"dd_strong",Q,2.0,False); print("NULL",kind,ex.st(x,nd))
ex.signals=orig
# random-time null: shuffle which days signals occur on (permute day labels of outcomes is not possible) -> use bootstrap of random bull bars w/ delta>0 at same count
rng=np.random.default_rng(3); allbull=ex.run(days,"delta_div",dict(k=1),2.0,False)
print("any-new-low-1bar bullish:",ex.st(allbull,nd))
