import numpy as np, pandas as pd, itertools, explore as ex
b5=pd.read_parquet("data/b5_full.parquet"); b5["delta"]=b5["pco"]
b5["poc"]=(b5.high+b5.low)/2
b5["dstd"]=b5["delta"].pow(2).rolling(78,min_periods=30).mean().pow(0.5).shift(1)   # same recipe, over all RTH bars
dates=sorted(set(b5.date)); 
def mk(seg_start,seg_end):
    D=[]
    for d in dates:
        g=b5[b5.date==d]
        if len(g)<70: continue
        t=g.index.strftime("%H:%M")
        i0=int(np.searchsorted(t,seg_start)); i1=int(np.searchsorted(t,seg_end))
        if i1-i0<6: continue
        w=g.iloc[:i1]
        D.append(dict(date=d,win=w,j0=i0,regime="sideways",prior=dict(val=0,vah=0,poc=0,high=0,low=0),on=dict(val=0,vah=0,poc=0,high=0,low=0)))
    return D
def show(tag,D,Q,rr=2.0,vmin=20000):
    t=ex.run(D,"dd_strong",dict(Q,vol_min=vmin),rr,False); s=ex.st(t,len(D)); 
    if len(t):
        cuts=np.array_split(np.arange(len(D)),4); pos={d["date"]:i for i,d in enumerate(D)}; t["i"]=t.date.map(pos)
        qs=[round(t[(t.i>=c[0])&(t.i<=c[-1])].r.mean(),2) for c in cuts]
    else: qs=[]
    print(f"{tag:34s} n={s['n']:4d} win={s['win']} avgR={s['avgR']} PF={s['PF']} sumR={s['sumR']} /day={s['perday']} q={qs}")
for seg,(a,b) in {"AM 09:30-11:00 (tuned window)":("09:30","11:00"),"MID 11:00-13:00":("11:00","13:00"),"PM 13:00-16:00":("13:00","16:00"),"ALL-after 11:00":("11:00","16:00")}.items():
    D=mk(a,b)
    for Q in (dict(k=5,z=0.5),dict(k=4,z=0.5),dict(k=6,z=0.5),dict(k=5,z=0.25),dict(k=5,z=0.75)):
        show(f"{seg} {Q}",D,Q)
