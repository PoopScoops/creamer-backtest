"""Download Binance USD-M futures aggTrades (free, public: data.binance.vision) day by day, reduce to 5m footprint bars
(open/high/low/close/volume/delta/poc) immediately, keep only bars -> data/crypto/<SYM>_<date>_bars.parquet. No raw ticks kept.
delta = buy-aggressor volume - sell-aggressor volume (is_buyer_maker==True means the SELLER was aggressor).
Usage: python crypto_fetch.py BTCUSDT 2025-01-01 2025-12-31"""
import io, os, sys, zipfile, urllib.request
import numpy as np, pandas as pd
sym, d0, d1 = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs("data/crypto", exist_ok=True)
def bars_from(df, tick):
    ts=pd.to_datetime(df["transact_time"],unit="ms",utc=True); px=df["price"].values; q=df["quantity"].values
    sgn=np.where(df["is_buyer_maker"].astype(str).str.lower().isin(["true","1"]),-1.0,1.0)
    df=pd.DataFrame({"ts":ts.dt.floor("5min"),"p":px,"q":q,"d":q*sgn,"pr":np.round(px/tick)*tick})
    g=df.groupby("ts")
    out=g.agg(open=("p","first"),high=("p","max"),low=("p","min"),close=("p","last"),volume=("q","sum"),delta=("d","sum"))
    poc=df.groupby(["ts","pr"]).q.sum().reset_index().sort_values("q").groupby("ts").tail(1).set_index("ts").pr
    out["poc"]=poc; return out
TICK={"BTCUSDT":10.0,"ETHUSDT":0.5}.get(sym,1.0)
for d in pd.date_range(d0,d1):
    f=f"data/crypto/{sym}_{d.date()}_bars.parquet"
    if os.path.exists(f): continue
    url=f"https://data.binance.vision/data/futures/um/daily/aggTrades/{sym}/{sym}-aggTrades-{d.date()}.zip"
    try: raw=urllib.request.urlopen(url,timeout=120).read()
    except Exception as e: print(d.date(),"skip",e); continue
    z=zipfile.ZipFile(io.BytesIO(raw)); name=z.namelist()[0]
    df=pd.read_csv(z.open(name))
    if "transact_time" not in df.columns: df.columns=["agg_trade_id","price","quantity","first_trade_id","last_trade_id","transact_time","is_buyer_maker"]
    bars_from(df,TICK).to_parquet(f); print(d.date(),len(df),flush=True)
