import itertools, numpy as np, pandas as pd, explore as ex
days=ex.load(); nd=len(days); dates=[d["date"] for d in days]; pos={d:i for i,d in enumerate(dates)}
grid=list(itertools.product((3,4,5,6,8),(0.25,0.5,0.75,1.0),(2.0,3.0)))
cache={}
for g in grid:
    t=ex.run(days,"dd_strong",dict(k=g[0],z=g[1]),g[2],False); t["i"]=t.date.map(pos); cache[g]=t
for nfold,start in ((4,.4),(6,.34)):
    cuts=[int(nd*(start+(1-start)*x/nfold)) for x in range(nfold+1)]
    allr=[]; picks=[]
    for a,b in zip(cuts[:-1],cuts[1:]):
        best=max(grid,key=lambda g: cache[g][cache[g].i<a].r.mean() if (cache[g].i<a).sum()>=25 else -9)
        o=cache[best][(cache[best].i>=a)&(cache[best].i<b)]; allr+=list(o.r); picks.append(best)
        print(f"  train<{a} pick k={best[0]} z={best[1]} rr={best[2]} -> OOS n={len(o)} avgR={o.r.mean():.2f}")
    r=np.array(allr); rng=np.random.default_rng(5); bs=[rng.choice(r,len(r)).mean() for _ in range(5000)]
    print(f"WALK-FORWARD {nfold} folds: OOS n={len(r)} avgR={r.mean():.3f} win={(r>0).mean():.2f} sumR={r.sum():.1f} CI95={np.percentile(bs,[2.5,97.5]).round(2)}")
# fixed-spec OOS (spec chosen from first 40% only)
a=int(nd*.4); best=max(grid,key=lambda g: cache[g][cache[g].i<a].r.mean() if (cache[g].i<a).sum()>=25 else -9)
o=cache[best][cache[best].i>=a]; print(f"Spec frozen on first 40pct: {best} -> remaining 60pct: n={len(o)} avgR={o.r.mean():.3f} win={(o.r>0).mean():.2f} PF={o.r[o.r>0].sum()/-o.r[o.r<0].sum():.2f}")
