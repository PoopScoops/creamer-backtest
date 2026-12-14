import itertools, copy, numpy as np, pandas as pd, explore as ex
days=ex.load(); nd=len(days); rng=np.random.default_rng(11)
grid=list(itertools.product((3,4,5,6,8),(0.25,0.5,0.75,1.0),(2.0,3.0)))
def best(D):
    res=[]
    for k,z,rr in grid:
        t=ex.run(D,"dd_strong",dict(k=k,z=z),rr,False)
        if len(t)>=60: res.append(t.r.mean())
    return (max(res) if res else -9, np.mean(res) if res else -9, len(res))
real=best(days); print("REAL best avgR (n>=60) %.3f, mean over configs %.3f, configs %d"%real)
NP=150; mx=[]; mn=[]
for p in range(NP):
    D=[]
    for d in days:
        w=d["win"].copy(); j0=d["j0"]; idx=np.arange(j0,len(w))
        dl=w["delta"].values.copy(); dl[j0:]=rng.permutation(dl[j0:]); w["delta"]=dl
        dd=dict(d); dd["win"]=w; D.append(dd)
    b=best(D); mx.append(b[0]); mn.append(b[1])
mx=np.array(mx); mn=np.array(mn)
print("PERM: best-of-grid avgR: median %.3f p95 %.3f max %.3f | P(best>=real)=%.3f  (n valid perms %d)"%(np.median(mx[mx>-9]),np.percentile(mx[mx>-9],95),mx.max(),np.mean(mx>=real[0]),(mx>-9).sum()))
print("PERM: mean-over-configs avgR median %.3f p95 %.3f | real mean %.3f | P(perm mean>=real mean)=%.3f"%(np.median(mn),np.percentile(mn,95),real[1],np.mean(mn>=real[1])))
