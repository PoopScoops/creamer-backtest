import numpy as np, pandas as pd, explore as ex
days=ex.load(); nd=len(days); cuts=np.array_split(np.arange(nd),4)
def row(tag,**kw):
    t=ex.run(days,"delta_div",dict(k=5),kw.pop("rr",2.0),kw.pop("be",False),**kw)
    pos={d["date"]:i for i,d in enumerate(days)}; t["i"]=t.date.map(pos)
    q=[(int(((t.i>=c[0])&(t.i<=c[-1])).sum()),round(t[(t.i>=c[0])&(t.i<=c[-1])].r.mean(),2)) for c in cuts]
    s=ex.st(t,nd); print(f"{tag:26s} n={s['n']} avgR={s['avgR']:.3f} PF={s['PF']} sumR={s['sumR']}  quarters {[x[1] for x in q]}")
row("base rr2")
row("rr2 BE",be=True)
row("rr3 trail1.0",rr=3.0,trail=1.0)
row("rr4 trail1.5",rr=4.0,trail=1.5)
row("rr6 trail1.0",rr=6.0,trail=1.0)
row("rr2 wide stop .25",wide=0.25)
row("rr2 wide stop .5",wide=0.5)
row("rr3 wide .25",rr=3.0,wide=0.25)
row("rr2 long only",sgnside="long")
row("rr2 short only",sgnside="short")
