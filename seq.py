import glob, itertools, numpy as np, pandas as pd, backtest2 as b2
bars=pd.read_parquet("data/bars5m.parquet"); m1=pd.read_parquet("data/ohlcv1m.parquet")
on=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("data/days/*_on1m.parquet"))])
days=b2.build_days(bars,m1,on,b2.P2()); nd=len(days); k=int(nd*.6); dev,test=days[:k],days[k:]
def st(t):
    if len(t)==0: return dict(n=0,win=np.nan,avgR=np.nan,PF=np.nan)
    r=t.r_net; g=r[r>0].sum(); l=-r[r<0].sum(); return dict(n=len(t),win=round((r>0).mean(),3),avgR=round(r.mean(),3),PF=round(g/l,2) if l>0 else 9.99)
rows=[]
for ms,wk,z,rr,tr,reg,disc in itertools.product([6,10],[0.15,0.25],[0.0,0.5],[0,1.5,2.0],[0,1.0],["off","on"],[False,True]):
    if rr==0 and tr==0: continue
    p=b2.P2(require_fib=False,require_discount=disc,max_seq=ms,wick_min=wk,delta_z=z,rr_fixed=rr,trail_r=tr,regime=reg,min_rr=1.0,zz_pts=40)
    if rr==0: p.rr_fixed=0; 
    d=st(b2.run_config(dev,p)); t=st(b2.run_config(test,p))
    rows.append(dict(ms=ms,wick=wk,z=z,rr=rr,trail=tr,reg=reg,disc=disc,**{"d_"+a:b for a,b in d.items()},**{"t_"+a:b for a,b in t.items()}))
df=pd.DataFrame(rows); df.to_csv("seq_grid.csv",index=False); pd.set_option("display.width",250)
c=df[df.d_n>=30].sort_values("d_avgR",ascending=False); print(len(df),"configs; dev n>=30:",len(c),"dev>0:",(c.d_avgR>0).mean().round(2),"test>0:",(c.t_avgR>0).mean().round(2))
print(c.head(10).to_string())
print("max n in any config dev/test:",df.d_n.max(),df.t_n.max())
