import itertools, numpy as np, pandas as pd, explore as ex
days=ex.load(); nd=len(days); k0=int(nd*.6); dev,test=days[:k0],days[k0:]; pos={d["date"]:i for i,d in enumerate(days)}
print("== neighbors, rr2 / rr3, full sample + dev/test ==")
for k,z in itertools.product((3,4,5,6,8),(0.25,0.5,0.75,1.0)):
    out=[]
    for rr in (2.0,3.0):
        t=ex.run(days,"dd_strong",dict(k=k,z=z),rr,False); d=ex.st(ex.run(dev,"dd_strong",dict(k=k,z=z),rr,False),k0); te=ex.st(ex.run(test,"dd_strong",dict(k=k,z=z),rr,False),nd-k0); s=ex.st(t,nd)
        out.append(f"rr{rr:.0f} n={s['n']} avg={s['avgR']:.2f} dev={d['avgR']:.2f}(n{d['n']}) test={te['avgR']:.2f}(n{te['n']})")
    print(f"k={k} z={z}: "+" | ".join(out))
