import itertools, numpy as np, pandas as pd, explore as ex
days=ex.load(); nd=len(days); cuts=np.array_split(np.arange(nd),4); pos={d["date"]:i for i,d in enumerate(days)}
def q4(t):
    t["i"]=t.date.map(pos); return [round(t[(t.i>=c[0])&(t.i<=c[-1])].r.mean(),2) if ((t.i>=c[0])&(t.i<=c[-1])).any() else None for c in cuts]
rows=[]
cfgs=[("delta_div",dict(k=k)) for k in (4,5,6)]+[("cd_div",dict(k=k,cdmin=c)) for k in (4,6,8) for c in (0,0.5,1.0)]+[("dd_nobull",dict(k=k)) for k in (4,6)]+[("dd_strong",dict(k=k,z=z)) for k in (4,6) for z in (0.5,1.0)]
for (f,q),rr in itertools.product(cfgs,(2.0,3.0)):
    t=ex.run(days,f,q,rr,False); s=ex.st(t,nd); print(f"{f:10s}{str(q):28s} rr{rr} n={s['n']:3d} avgR={s['avgR']:6.3f} PF={s['PF']:.2f} q={q4(t)}")
