"""Block 1: price-only setups on full RTH (5m from 1m). Long-side logic in mirrored space."""
import glob, itertools, numpy as np, pandas as pd, backtest as bt1, backtest2 as b2
ET=bt1.ET
def load_full():
    m1=bt1.normalize_ohlcv(pd.read_parquet("data/ohlcv1m.parquet"))
    on=bt1.normalize_ohlcv(pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("data/days/*_on1m.parquet"))]))
    p=b2.P2(); prof=bt1.profiles_from_1m(m1,p)
    tod=m1["ts"].dt.strftime("%H:%M"); rth=m1[(tod>="09:30")&(tod<"16:00")]
    on["label"]=(on["ts"]+pd.Timedelta(hours=6)).dt.date
    days=[]; dates=list(prof.index)
    for k in range(1,len(dates)):
        d=dates[k]; g=rth[rth["ts"].dt.date==d]
        if len(g)<380: continue
        b=g.groupby(g["ts"].dt.floor("5min")).agg(open=("open","first"),high=("high","max"),low=("low","min"),close=("close","last"),volume=("volume","sum"))
        og=on[on.label==d]
        if len(og)<200: continue
        pv=prof.loc[dates[k-1]]
        tp=(g.high+g.low+g.close)/3; vw=(tp*g.volume).groupby(g["ts"].dt.floor("5min")).sum().cumsum()/g.volume.groupby(g["ts"].dt.floor("5min")).sum().cumsum()
        days.append(dict(date=d,b=b,vwap=vw.values,pv=pv.to_dict(),onh=float(og.high.max()),onl=float(og.low.min()),
                         po=float(g.open.iloc[0])))
    return days
def sim(days,fam,q,rr,t_end,be=False,cost=0.5,maxn=2):
    out=[]
    for dd in days:
        b=dd["b"]; ts=b.index; n=len(b)
        o,h,l,c=(b[k].values for k in ("open","high","low","close")); v=b.volume.values
        endi=int(np.searchsorted(ts.strftime("%H:%M").values,t_end))
        for s in (1,-1):
            pass
        pos=None; cnt=0; cons=0
        for j in range(3,min(endi,n-1)):
            if pos:
                s=pos["s"]; hh,ll,oo,cc=((h[j],l[j],o[j],c[j]) if s==1 else (-l[j],-h[j],-o[j],-c[j]))
                px=None
                if oo<=pos["st"]: px=oo
                elif ll<=pos["st"]: px=pos["st"]
                elif hh>=pos["tg"]: px=pos["tg"]
                elif j==min(endi,n-1)-1: px=cc
                elif be and hh>=pos["e"]+pos["r"]: pos["st"]=max(pos["st"],pos["e"])
                if px is not None:
                    r=(px-pos["e"]-cost)/pos["r"]; out.append(dict(date=dd["date"],s=s,r=r,risk=pos["r"]))
                    cnt+=1; cons=cons+1 if r<-0.05 else 0; pos=None
            if pos is None and cnt<maxn and cons<2 and j<min(endi,n-1)-1:
                for s in (1,-1):
                    if s==1: O,H,L,C=o,h,l,c; pv=dd["pv"]; onl=dd["onl"]; onh=dd["onh"]; vw=dd["vwap"]
                    else: O,H,L,C=-o,-l,-h,-c; pv=dict(val=-dd["pv"]["vah"],vah=-dd["pv"]["val"],poc=-dd["pv"]["poc"],low=-dd["pv"]["high"],high=-dd["pv"]["low"]); onl=-dd["onh"]; onh=-dd["onl"]; vw=-dd["vwap"]
                    if v[j]<q.get("vmin",0): continue
                    st=tg=None
                    if fam=="sweep":   # wick below a reference low then close back above it
                        ref=min(pv["low"],onl) if q["ref"]=="min" else (pv["low"] if q["ref"]=="pdl" else onl)
                        if L[j]<ref and C[j]>ref and C[j]>O[j]: st=L[j]-.5
                    elif fam=="va_reject":
                        ref=pv["val"]
                        if L[j]<ref and C[j]>ref and C[j]>O[j]: st=L[j]-.5; tg=pv["poc"]
                    elif fam=="vwap_pb":   # above vwap trend, pullback touches vwap, bullish bar
                        if j>=6 and np.all(C[j-5:j-1]>vw[j-5:j-1]) and L[j]<=vw[j] and C[j]>O[j] and C[j]>vw[j]: st=L[j]-.5
                    elif fam=="orb":
                        k=q["n"]
                        if j>k and j<=k+q.get("win",20):
                            hi=H[:k].max()
                            if C[j]>hi and C[j-1]<=hi: st=max(L[:k].min(),C[j]-q.get("cap",60))-.5
                    elif fam=="gap_fade":
                        pass
                    if st is None: continue
                    e=C[j]; r=e-st
                    if r<q.get("minr",8) or r>q.get("maxr",120): continue
                    tgt=e+rr*r
                    if tg is not None and q.get("poct") and tg>e and (tg-e)/r>=1: tgt=tg
                    pos=dict(s=s,e=e,st=st,tg=tgt,r=r); break
    return pd.DataFrame(out)
def stt(t,nd):
    if len(t)==0: return dict(n=0,win=np.nan,avgR=np.nan,PF=np.nan,sumR=0.0)
    r=t.r; g=r[r>0].sum(); l=-r[r<0].sum()
    return dict(n=len(t),win=round((r>0).mean(),3),avgR=round(r.mean(),3),PF=round(g/l,2) if l>0 else 9.99,sumR=round(r.sum(),1))
if __name__=="__main__":
    days=load_full(); nd=len(days); k=int(nd*.6); dev,test=days[:k],days[k:]
    print("days",nd)
    grid=[("sweep",dict(ref=r)) for r in ("min","pdl","onl")]+[("va_reject",dict(poct=pt)) for pt in (False,True)]+[("vwap_pb",{})]+[("orb",dict(n=n)) for n in (3,6)]
    rows=[]
    for (fam,q),rr,tend,vmin in itertools.product(grid,[1.0,1.5,2.0],["11:00","13:00","15:30"],[0,20000]):
        qq=dict(q,vmin=vmin); d=stt(sim(dev,fam,qq,rr,tend),k); t=stt(sim(test,fam,qq,rr,tend),nd-k)
        rows.append(dict(fam=fam,q=str(q),rr=rr,tend=tend,vmin=vmin,**{"d_"+a:b for a,b in d.items()},**{"t_"+a:b for a,b in t.items()}))
    df=pd.DataFrame(rows); df.to_csv("full_grid.csv",index=False); pd.set_option("display.width",250)
    c=df[df.d_n>=40].sort_values("d_avgR",ascending=False)
    print(len(df),"configs;",len(c),"with dev n>=40; dev>0 share",(c.d_avgR>0).mean().round(2),"test>0 share",(c.t_avgR>0).mean().round(2))
    print(c.head(12)[["fam","q","rr","tend","vmin","d_n","d_avgR","d_PF","t_n","t_avgR","t_PF"]].to_string())
