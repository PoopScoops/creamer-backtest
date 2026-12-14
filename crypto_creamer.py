import glob, sys, numpy as np, pandas as pd, backtest as bt1, backtest2 as b2
sym="BTCUSDT"
fs=sorted(glob.glob(f"data/crypto/{sym}_*_bars.parquet")); b=pd.concat([pd.read_parquet(f) for f in fs]).sort_index(); b=b[~b.index.duplicated()]
b.index=b.index.tz_convert("America/New_York"); b=b.dropna(subset=["close"])
ref=b["close"].rolling(288,min_periods=1).median()
def vprofile(g,tickbps=2.0):
    """value area from 5m bars: spread volume evenly over each bar's range in price ticks (tick=tickbps bps of mid)"""
    mid=g.close.mean(); tick=mid*tickbps/1e4
    lo=np.floor(g.low.min()/tick); hi=np.ceil(g.high.max()/tick); n=int(hi-lo)+1
    vol=np.zeros(n)
    for h,l,v in zip(g.high.values,g.low.values,g.volume.values):
        a=int(np.floor(l/tick)-lo); c=int(np.floor(h/tick)-lo); vol[a:c+1]+=v/(c-a+1)
    px=(lo+np.arange(n))*tick; va=bt1.value_area(px,vol,0.70)
    if va: va.update(high=float(g.high.max()),low=float(g.low.min()))
    return va
dates=sorted(set(b.index.date)); prof={}
for d in dates:
    g=b[(b.index.date==d)&(b.index.strftime("%H:%M")>="09:30")&(b.index.strftime("%H:%M")<"16:00")]
    if len(g)>60: prof[d]=vprofile(g)
D=[]
for k in range(2,len(dates)):
    d,pv,p2=dates[k],dates[k-1],dates[k-2]
    if pv not in prof or p2 not in prof or prof[pv] is None or prof[p2] is None: continue
    t0=pd.Timestamp(f"{pv} 09:30",tz=b.index.tz); on0=pd.Timestamp(f"{pv} 16:00",tz=b.index.tz); o=pd.Timestamp(f"{d} 09:30",tz=b.index.tz); c=pd.Timestamp(f"{d} 11:00",tz=b.index.tz)
    win=b.loc[t0:c]; win=win[win.index<c]
    if len(win)<250: continue
    j0=int(win.index.searchsorted(o)); i_on=int(win.index.searchsorted(on0))
    ong=win.iloc[i_on:j0]
    if len(ong)<30: continue
    ov=vprofile(ong)
    if ov is None: continue
    scale=1e4/win["close"].iloc[j0]                    # price -> bps relative to today's open
    w=win.copy()
    for col in ("open","high","low","close","poc"): w[col]=(w[col]-win["close"].iloc[j0])*scale
    f=lambda x:{kk:(vv-win["close"].iloc[j0])*scale for kk,vv in x.items()}
    P,O=f(prof[pv]),f(ov); P2_,P1=prof[p2],prof[pv]
    reg="up" if (P1["val"]>P2_["val"] and P1["vah"]>P2_["vah"]) else "down" if (P1["val"]<P2_["val"] and P1["vah"]<P2_["vah"]) else "sideways"
    w["dstd"]=np.nan
    D.append(dict(date=d,win=w,i_on=i_on,j0=j0,regime=reg,prior=P,on=O))
full_d=b["delta"]; 
# delta RMS over trailing 78 bars of the full series (shifted), aligned to window
rms=full_d.pow(2).rolling(78,min_periods=30).mean().pow(0.5).shift(1)
for dd in D: dd["win"]["dstd"]=rms.reindex(dd["win"].index).values
print("pseudo-days",len(D))
def st(t):
    if len(t)==0: return "n=0"
    r=t.r_net; g=r[r>0].sum(); l=-r[r<0].sum(); return f"n={len(t)} win={(r>0).mean():.2f} avgR={r.mean():.3f} PF={g/l if l>0 else 9.99:.2f} sumR={r.sum():.1f} /day={len(t)/len(D):.2f}"
base=dict(tick=0.25,zz_pts=60.0,wick_min=0.25,delta_z=0.5,max_seq=8,vol_min=0.0,min_rr=1.0,be_after_r=1.0)
for cost in (0.0,6.0):
    print("== cost",cost,"bps (R is net of cost)")
    for tag,kw in {"FAITHFUL (disc+fib+seq, swing/POC targets)":{}, "no fib":dict(require_fib=False), "no discount":dict(require_discount=False), "no fib, no discount":dict(require_fib=False,require_discount=False),
                   "no fib/disc, fixed 2R":dict(require_fib=False,require_discount=False,rr_fixed=2.0),"faithful + regime on":dict(regime="on"),"swing=overnight":dict(swing_mode="overnight"),"swing=prior_rth":dict(swing_mode="prior_rth")}.items():
        p=b2.P2(**base,cost_pts=cost,**kw); t=b2.run_config(D,p); print(f"{tag:46s}",st(t),"|",{k:v for k,v in b2.FUN.items() if k!='days_tradable'} if tag.startswith("FAITH") else "")
