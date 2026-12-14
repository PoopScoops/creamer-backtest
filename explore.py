"""Exploratory search (NOT a faithful rebuild). Dev = first 60% of days, test = last 40%.
Signal families, long-side in mirrored space. Sim: enter at signal bar close, stop/target in R, BE option,
time exit 11:00, one position at a time, max 2/day, stop after 2 losses, cost 0.5pt."""
import glob, itertools, sys, numpy as np, pandas as pd
import backtest2 as b2, backtest as bt1

def load():
    bars=pd.read_parquet("data/bars5m.parquet"); m1=pd.read_parquet("data/ohlcv1m.parquet")
    on=pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("data/days/*_on1m.parquet"))])
    return b2.build_days(bars,m1,on,b2.P2())

def signals(fam, m, vol, j, j0, ctx, q):
    o,h,l,c,d,poc,s=(m[k] for k in ("o","h","l","c","d","poc","s"))
    if vol[j]<q.get("vol_min",20000) or np.isnan(s[j]): return None
    bull = c[j]>o[j] and d[j]>0
    if fam=="absorb_flip":
        if not bull: return None
        k=q["k"]
        for a in range(j-1,max(j-k,j0)-1,-1):
            ra=h[a]-l[a]
            if ra<=0 or np.isnan(s[a]): continue
            if (min(o[a],c[a])-l[a])/ra<q["wick"]: continue
            if d[a]>-q["z"]*s[a]: continue
            if l[a]>np.min(l[max(j0,a-6):j+1]): continue      # A makes the local low
            if q.get("disc") and not l[a]<ctx["either"]: continue
            return l[a], None
        return None
    if fam=="val_reclaim":     # closed below value area earlier, now bull bar closes back inside
        if not bull or j-1<j0: return None
        below=[x for x in range(max(j0,j-q["k"]),j) if c[x]<ctx["either"]]
        if not below or c[j]<ctx["either"]: return None
        return np.min(l[below[0]:j+1]), ctx["poc"]
    if fam=="delta_div":       # new low in window but delta positive on bar: buyers absorbing at lows
        if not bull or j-q["k"]<j0: return None
        if l[j]>np.min(l[max(j0,j-q["k"]):j]): return None
        return l[j], None
    if fam=="cd_div":          # new k-bar low while net delta over window is positive, bullish bar
        if not bull or j-q["k"]<j0: return None
        if l[j]>np.min(l[max(j0,j-q["k"]):j]): return None
        if np.sum(d[max(j0,j-q["k"]):j+1])<=q.get("cdmin",0)*s[j]: return None
        return l[j], None
    if fam=="dd_nobull":       # delta_div without requiring close>open (delta>0 only)
        if d[j]<=0 or j-q["k"]<j0: return None
        if l[j]>np.min(l[max(j0,j-q["k"]):j]): return None
        return l[j], None
    if fam=="mom":             # continuation: bullish bar closes at new k-bar high with strong buyer delta
        if not bull or j-q["k"]<j0: return None
        if c[j]<np.max(h[max(j0,j-q["k"]):j]): return None
        if d[j]<q["z"]*s[j]: return None
        return l[j], None
    if fam=="absorb2":         # strong sell-delta bar at new low that closes in upper half (absorbed); next bar bullish, delta>0, closes above A high
        a=j-1
        if a-q["k"]<j0 or not (c[j]>o[j] and d[j]>0 and c[j]>h[a]): return None
        if d[a]>-q["z"]*s[a] or l[a]>np.min(l[max(j0,a-q["k"]):a]): return None
        if c[a]<l[a]+0.5*(h[a]-l[a]): return None
        return min(l[a],l[j]), None
    if fam=="dd_strong":       # delta_div with delta above z*rms
        if not bull or j-q["k"]<j0: return None
        if l[j]>np.min(l[max(j0,j-q["k"]):j]): return None
        if d[j]<q["z"]*s[j]: return None
        return l[j], None
    return None

def run(days, fam, q, rr, be, sgnside="both", regime="off", trail=0.0, wide=0.0, nextopen=False, cost=0.5):
    out=[]
    for dd in days:
        reg=dd["regime"]; sides=[]
        if sgnside in("long","both") and (regime=="off" or reg=="up"): sides.append(1)
        if sgnside in("short","both") and (regime=="off" or reg=="down"): sides.append(-1)
        pr,on=dd["prior"],dd["on"]
        ctx={1:dict(either=max(pr["val"],on["val"]),poc=pr["poc"]),
             -1:dict(either=-min(pr["vah"],on["vah"]),poc=-pr["poc"])}
        win,j0=dd["win"],dd["j0"]; V={s:b2._view(win,s) for s in (1,-1)}
        ts=win.index; n=len(win); pos=None; cnt=0; cons=0
        for j in range(j0,n):
            if pos:
                m=V[pos["s"]][0]; hh,ll,oo,cc=m["h"][j],m["l"][j],m["o"][j],m["c"][j]; px=None
                if oo<=pos["st"]: px=oo
                elif ll<=pos["st"]: px=pos["st"]
                elif hh>=pos["tg"]: px=pos["tg"]
                elif j==n-1: px=cc
                elif be and hh>=pos["e"]+pos["r"]: pos["st"]=max(pos["st"],pos["e"])
                if px is None and trail>0 and hh>=pos["e"]+pos["r"]: pos["st"]=max(pos["st"],hh-trail*pos["r"])
                if px is not None:
                    r=(px-pos["e"]-cost)/pos["r"]; out.append(dict(date=dd["date"],side=pos["s"],r=r,risk=pos["r"]))
                    cnt+=1; cons=cons+1 if r<-0.05 else 0; pos=None
            if not pos and cnt<2 and cons<2 and j<n-1:
                for s in sides:
                    m,vol=V[s]; sg=signals(fam,m,vol,j,j0,ctx[s],q)
                    if not sg: continue
                    stop=sg[0]-0.5-wide*(m["h"][j]-sg[0]); e=m["c"][j]; r=e-stop
                    if r<q.get("minrisk",8) or r>q.get("maxrisk",120): continue
                    if nextopen:
                        e=m["o"][j+1]; r=e-stop
                        if r<=2: continue
                    tg=e+rr*r
                    if sg[1] is not None and q.get("poc_t"): 
                        if sg[1]>e and (sg[1]-e)/r>=1.0: tg=sg[1]
                    pos=dict(s=s,e=e,st=stop,tg=tg,r=r); break
    return pd.DataFrame(out)

def st(t,nd):
    if len(t)==0: return dict(n=0,win=np.nan,avgR=np.nan,PF=np.nan,sumR=0.0,perday=0.0)
    r=t.r; g=r[r>0].sum(); l=-r[r<0].sum()
    return dict(n=len(t),win=round((r>0).mean(),3),avgR=round(r.mean(),3),PF=round(g/l,2) if l>0 else 9.99,sumR=round(r.sum(),1),perday=round(len(t)/nd,2))

if __name__=="__main__":
    days=load(); k=int(len(days)*.6); dev,test=days[:k],days[k:]
    grid=[]
    for k_,w,z,disc in itertools.product([6,12],[0.15,0.25],[0.0,0.5,1.0],[False,True]):
        grid.append(("absorb_flip",dict(k=k_,wick=w,z=z,disc=disc)))
    for k_,pt in itertools.product([3,6,12],[False,True]):
        grid.append(("val_reclaim",dict(k=k_,poc_t=pt)))
    for k_ in (6,12,18): grid.append(("delta_div",dict(k=k_)))
    rows=[]
    for (fam,q),rr,be,reg,side in itertools.product(grid,[1.0,1.5,2.0],[False,True],["off","on"],["both","long"]):
        d=st(run(dev,fam,q,rr,be,side,reg),len(dev)); t=st(run(test,fam,q,rr,be,side,reg),len(test))
        rows.append(dict(fam=fam,q=str(q),rr=rr,be=be,reg=reg,side=side,**{"d_"+a:b for a,b in d.items()},**{"t_"+a:b for a,b in t.items()}))
    df=pd.DataFrame(rows); df.to_csv("explore_grid.csv",index=False)
    print(len(df),"configs")
    c=df[df.d_n>=30].sort_values("d_avgR",ascending=False)
    pd.set_option("display.width",250,"display.max_colwidth",60)
    print(c.head(15)[["fam","q","rr","be","reg","side","d_n","d_win","d_avgR","d_PF","t_n","t_win","t_avgR","t_PF"]].to_string())
    print("\nconfigs with n>=30 dev:",len(c),"; share with dev avgR>0:",(c.d_avgR>0).mean().round(2),"; share with test avgR>0:",(c.t_avgR>0).mean().round(2))
    print("median test avgR of all n>=30 configs:",c.t_avgR.median())
