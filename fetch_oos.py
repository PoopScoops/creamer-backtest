"""Trades-only (09:30-11:00 ET) pull of OLDER days for out-of-sample test. Hard cap via --cap (est $). Prices free via get_cost first."""
import argparse, os, sys, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from backtest import Params, make_bars_raw, normalize_trades
ap=argparse.ArgumentParser(); ap.add_argument("--start"); ap.add_argument("--end"); ap.add_argument("--cap",type=float,default=3.0); ap.add_argument("--dry-run",action="store_true"); a=ap.parse_args()
import databento as db
client=db.Historical(os.environ["DATABENTO_API_KEY"]); base=dict(dataset="GLBX.MDP3",symbols="MNQ.v.0",stype_in="continuous")
utc=lambda d,hm: pd.Timestamp(f"{d.date()} {hm}",tz="America/New_York").tz_convert("UTC").isoformat()
os.makedirs("data/oos",exist_ok=True)
days=pd.bdate_range(a.start,a.end); costs={d:float(client.metadata.get_cost(schema="trades",start=utc(d,"09:30"),end=utc(d,"11:00"),**base)) for d in days}
for d,c in costs.items(): print(d.date(),round(c,4))
done={os.path.basename(f)[:10] for f in os.listdir("data/oos")}
chosen=[];run=0.0
for d in sorted(costs,reverse=True):          # newest first (closest to our sample)
    if str(d.date()) in done: continue
    if run+costs[d]>a.cap: break
    chosen.append(d); run+=costs[d]
print(f"chosen {len(chosen)} days est ${run:.2f} (cap ${a.cap}) {min(chosen).date() if chosen else None}->{max(chosen).date() if chosen else None}")
if a.dry_run or not chosen: raise SystemExit
p=Params(); spent=0.0
for d in chosen:
    if spent+costs[d]>a.cap: break
    t=client.timeseries.get_range(schema="trades",start=utc(d,"09:30"),end=utc(d,"11:00"),**base).to_df(); spent+=costs[d]
    open("data/ledger_oos.csv","a").write(f"{d.date()},{costs[d]:.4f}\n")
    if len(t): make_bars_raw(normalize_trades(t.reset_index()),p).to_parquet(f"data/oos/{d.date()}_bars.parquet")
    print(d.date(),f"spent ${spent:.2f}",flush=True)
print("done est $%.2f"%spent)
