import glob, itertools, pandas as pd, numpy as np, backtest2 as b2
bars=pd.read_parquet("data/bars5m.parquet"); m1=pd.read_parquet("data/ohlcv1m.parquet")
on=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("data/days/*_on1m.parquet"))])
base=b2.P2(); days=b2.build_days(bars,m1,on,base)
k=int(len(days)*0.6); dev,test=days[:k],days[k:]
print("days",len(days),"dev",len(dev),"test",len(test))
def st(t):
    if len(t)==0: return dict(n=0,win=np.nan,avgR=np.nan,PF=np.nan,sumR=0)
    r=t.r_net; g=r[r>0].sum(); l=-r[r<0].sum()
    return dict(n=len(t),win=round((r>0).mean(),3),avgR=round(r.mean(),3),PF=round(g/l,2) if l>0 else np.inf,sumR=round(r.sum(),2))
rows=[]
for sm,rg,z in itertools.product(["zigzag","overnight","prior_rth"],["on","off"],[0.5,1.0]):
    p=b2.P2(swing_mode=sm,regime=rg,delta_z=z)
    d=st(b2.run_config(dev,p)); t=st(b2.run_config(test,p)); f=dict(b2.FUN)
    rows.append(dict(swing=sm,regime=rg,z=z,**{"dev_"+a:b for a,b in d.items()},**{"test_"+a:b for a,b in t.items()}))
df=pd.DataFrame(rows); pd.set_option("display.width",200); print(df.to_string())
df.to_csv("study2_grid.csv",index=False)
