import numpy as np, pandas as pd, explore as ex, backtest2 as b2, glob
days=ex.load(); nd=len(days); q=np.array_split(np.arange(nd),4)
def fold(tag,fn):
    out=[]
    for ix in q:
        t=fn([days[i] for i in ix]); out.append((len(t),round(t.r.mean() if "r" in t else t.r_net.mean(),2) if len(t) else None))
    print(tag,out)
fold("delta_div k6 rr2",lambda D:ex.run(D,"delta_div",dict(k=6),2.0,False))
fold("delta_div k5 rr2",lambda D:ex.run(D,"delta_div",dict(k=5),2.0,False))
fold("delta_div k6 rr3",lambda D:ex.run(D,"delta_div",dict(k=6),3.0,False))
fold("delta_div k4 rr2",lambda D:ex.run(D,"delta_div",dict(k=4),2.0,False))
p=b2.P2(require_fib=False,require_discount=False,max_seq=6,wick_min=0.25,delta_z=0.0,rr_fixed=2.0,trail_r=1.0,min_rr=1.0)
fold("faithful seq (dev-best)",lambda D:b2.run_config(D,p))
