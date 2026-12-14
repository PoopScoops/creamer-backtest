import itertools, numpy as np, pandas as pd, explore as ex
days=ex.load(); nd=len(days); cuts=[int(nd*x) for x in (.4,.55,.7,.85,1.0)]
grid=list(itertools.product([3,4,5,6,8,10],[1.5,2.0,3.0],[False,True]))
cache={g:ex.run(days,"delta_div",dict(k=g[0]),g[1],g[2]) for g in grid}
dates=[d["date"] for d in days]; pos={d:i for i,d in enumerate(dates)}
for g,t in cache.items(): t["i"]=t.date.map(pos)
allr=[]
for a,b in zip(cuts[:-1],cuts[1:]):
    best=max(grid,key=lambda g: cache[g][cache[g].i<a].r.mean() if (cache[g].i<a).sum()>=25 else -9)
    oos=cache[best][(cache[best].i>=a)&(cache[best].i<b)]
    base=cache[(5,2.0,False)]; bo=base[(base.i>=a)&(base.i<b)]
    print(f"train<{a} pick {best} -> OOS n={len(oos)} avgR={oos.r.mean():.3f}   (fixed k5/rr2: n={len(bo)} avgR={bo.r.mean():.3f})"); allr+=list(oos.r)
r=np.array(allr); print("walk-forward OOS pooled: n=%d avgR=%.3f win=%.2f sumR=%.1f"%(len(r),r.mean(),(r>0).mean(),r.sum()))
