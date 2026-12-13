"""Phase 1 backtest of the Chris Creamer-style order-flow process on NQ/MNQ trades.

Source rules (from public write-ups of his interviews, not an audited spec):
  Environment : value area migrating up/down over recent sessions (daily proxy for his 1h/4h read)
  Location    : discount outside prior value area + Fib 70.5-88.6 retrace of the prior swing
  Confirm     : 5m absorption bar (wick + volume at extreme + strongly opposite delta),
                then dominance shift (reversal bar, higher low, pullback that holds, delta flips)
  Execute     : stop beyond failure low; target nearest swing/POC/VAH giving >= min_rr
  Risk        : first 90 min of NY, max 2 trades, stop after 2 consecutive losses

Every threshold marked "my choice" below is an interpretation, NOT Creamer's number.

Input trades: columns ts_event, price, size, side ('B' buyer-initiated, 'A' seller-initiated).
Databento trades schema: side 'B' = buy aggressor, 'A' = sell aggressor.

Hybrid data mode (cheaper): pass ohlcv1m (full-RTH 1-minute bars) alongside trades covering only the
first 90 minutes. Prior-session value area is then APPROXIMATED by spreading each 1m bar's volume
evenly across its high-low range, instead of using true tick volume.

Short side is handled by mirroring prices (negating) so one code path serves both.
"""
from __future__ import annotations

import sys
from collections import Counter
from dataclasses import dataclass

import numpy as np
import pandas as pd

ET = "America/New_York"
FUNNEL: Counter = Counter()   # how many candidate setups survive each gate (diagnostic)


@dataclass
class Params:
    tf: str = "5min"
    tick: float = 0.25
    open_time: str = "09:30"
    cutoff_time: str = "11:00"          # 90 minutes of NY (his stated window)
    va_pct: float = 0.70                # standard value area
    delta_z: float = 1.0                # my choice: "strongly negative" = delta <= -1.0 x RMS delta
    delta_window: int = 78              # my choice: RMS over prior bars
    wick_min: float = 0.35              # my choice: lower wick >= 35% of bar range
    poc_third: bool = True              # my choice: bar POC in the extreme third
    fib_lo: float = 0.705               # his Fib levels
    fib_hi: float = 0.886
    min_swing_pts: float = 60.0         # my choice: ignore tiny swings
    require_fib: bool = True
    require_outside_value: bool = True
    require_regime: bool = True         # longs only in value-up, shorts only in value-down
    min_rr: float = 1.5                 # his stated floor
    max_risk_pts: float = 40.0          # my choice
    stop_buffer_ticks: int = 2          # my choice
    be_after_r: float = 1.0             # my choice: stop to breakeven after +1R
    max_trades: int = 2                 # his: 1-2 trades/day
    max_consec_losses: int = 2          # his: stop after two
    cost_pts: float = 0.5               # my choice: round-trip slippage+fees in index points
    direction: str = "both"             # long | short | both
    gex_filter: str | None = None       # None | 'positive' | 'negative'
    use_gex_targets: bool = False       # add call/put wall as target candidates


# ------------------------------------------------------------------ data prep

def normalize_trades(df: pd.DataFrame) -> pd.DataFrame:
    d = df if "ts_event" in df.columns else df.reset_index()
    ts = pd.to_datetime(d["ts_event"], utc=True).dt.tz_convert(ET)
    out = pd.DataFrame({
        "ts": ts,
        "price": d["price"].astype(float).values,
        "size": d["size"].astype(float).values,
        "side": d["side"].astype(str).values,
    })
    return out.sort_values("ts", kind="stable").reset_index(drop=True)


def normalize_ohlcv(df: pd.DataFrame) -> pd.DataFrame:
    d = df if "ts_event" in df.columns else df.reset_index()
    ts = pd.to_datetime(d["ts_event"], utc=True).dt.tz_convert(ET)
    out = pd.DataFrame({"ts": ts})
    for k in ("open", "high", "low", "close", "volume"):
        out[k] = d[k].astype(float).values
    return out.sort_values("ts", kind="stable").reset_index(drop=True)


def value_area(prices, sizes, pct=0.70):
    """Standard 70% value area: expand from the POC by the heavier pair of rows."""
    s = pd.Series(np.asarray(sizes, float), index=np.asarray(prices, float))
    s = s.groupby(level=0).sum().sort_index()
    p, v = s.index.values, s.values
    if len(v) == 0:
        return None
    ip = int(np.argmax(v))
    lo = hi = ip
    acc, tot = v[ip], v.sum()
    while acc < pct * tot and (lo > 0 or hi < len(v) - 1):
        up = v[hi + 1:hi + 3].sum() if hi < len(v) - 1 else -1.0
        dn = v[max(lo - 2, 0):lo].sum() if lo > 0 else -1.0
        if up >= dn:
            take = v[hi + 1:hi + 3]
            acc += take.sum()
            hi += len(take)
        else:
            take = v[max(lo - 2, 0):lo]
            acc += take.sum()
            lo -= len(take)
    return dict(val=float(p[lo]), vah=float(p[hi]), poc=float(p[ip]))


def session_profiles(trades: pd.DataFrame, p: Params) -> pd.DataFrame:
    t = trades
    tod = t["ts"].dt.strftime("%H:%M")
    rth = t[(tod >= p.open_time) & (tod < "16:00")]
    rows = {}
    for d, g in rth.groupby(rth["ts"].dt.date):
        va = value_area(g["price"].values, g["size"].values, p.va_pct)
        if va:
            va.update(high=float(g["price"].max()), low=float(g["price"].min()))
            rows[d] = va
    return pd.DataFrame.from_dict(rows, orient="index").sort_index()


def _spread(g: pd.DataFrame, tick: float):
    """Spread each bar's volume evenly over the ticks between its low and high."""
    lo = np.round(g["low"].values / tick).astype(np.int64)
    hi = np.round(g["high"].values / tick).astype(np.int64)
    n = np.maximum(hi - lo + 1, 1)
    starts = np.cumsum(n) - n
    ticks = np.repeat(lo, n) + (np.arange(n.sum()) - np.repeat(starts, n))
    vol = np.repeat(g["volume"].values / n, n)
    return ticks * tick, vol


def profiles_from_1m(m1: pd.DataFrame, p: Params) -> pd.DataFrame:
    tod = m1["ts"].dt.strftime("%H:%M")
    rth = m1[(tod >= p.open_time) & (tod < "16:00")]
    rows = {}
    for d, g in rth.groupby(rth["ts"].dt.date):
        px, vol = _spread(g, p.tick)
        va = value_area(px, vol, p.va_pct)
        if va:
            va.update(high=float(g["high"].max()), low=float(g["low"].min()))
            rows[d] = va
    return pd.DataFrame.from_dict(rows, orient="index").sort_index()


def bars_from_1m(m1: pd.DataFrame, p: Params) -> pd.DataFrame:
    tod = m1["ts"].dt.strftime("%H:%M")
    rth = m1[(tod >= p.open_time) & (tod < "16:00")]
    g = rth.groupby(rth["ts"].dt.floor(p.tf))
    bars = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                 close=("close", "last"), volume=("volume", "sum"))
    bars.index.name = "bar"
    for k in ("delta", "poc", "dstd"):
        bars[k] = np.nan          # no order flow in prior-session bars; only used for swing/levels
    return bars


def add_dstd(bars: pd.DataFrame, p: Params) -> pd.DataFrame:
    bars["dstd"] = (bars["delta"].pow(2).rolling(p.delta_window, min_periods=30)
                    .mean().pow(0.5).shift(1))
    return bars


def make_bars(trades: pd.DataFrame, p: Params) -> pd.DataFrame:
    return add_dstd(make_bars_raw(trades, p), p)


def make_bars_raw(trades: pd.DataFrame, p: Params) -> pd.DataFrame:
    """5m footprint bars from ticks (no rolling delta stat yet, so days can be built separately)."""
    t = trades
    buy = np.where(t["side"] == "B", t["size"], 0.0)
    sell = np.where(t["side"] == "A", t["size"], 0.0)
    df = pd.DataFrame({"bar": t["ts"].dt.floor(p.tf), "price": t["price"],
                       "size": t["size"], "delta": buy - sell})
    bars = df.groupby("bar").agg(open=("price", "first"), high=("price", "max"),
                                 low=("price", "min"), close=("price", "last"),
                                 volume=("size", "sum"), delta=("delta", "sum"))
    prof = (df.groupby(["bar", "price"])["size"].sum().reset_index()
              .sort_values(["bar", "size", "price"]))
    bars["poc"] = prof.groupby("bar").tail(1).set_index("bar")["price"]
    return bars


# ------------------------------------------------------------------ signal

def _view(win: pd.DataFrame, sgn: int) -> dict:
    o, h, l, c = (win[k].values for k in ("open", "high", "low", "close"))
    d, poc, s = win["delta"].values, win["poc"].values, win["dstd"].values
    if sgn == 1:
        return dict(o=o, h=h, l=l, c=c, d=d, poc=poc, s=s)
    return dict(o=-o, h=-l, l=-h, c=-c, d=-d, poc=-poc, s=s)


def _detect(m: dict, j: int, j0: int, ctx: dict, p: Params):
    """Long-side detection in (possibly mirrored) space. a=absorption, b=reversal, j=entry bar."""
    a, b = j - 2, j - 1
    if a < max(j0, 2):
        return None
    o, h, l, c, d, poc, s = (m[k] for k in ("o", "h", "l", "c", "d", "poc", "s"))
    ra = h[a] - l[a]
    if ra <= 0 or np.isnan(s[a]):
        return None
    FUNNEL["bars_checked"] += 1
    if (min(o[a], c[a]) - l[a]) / ra < p.wick_min:
        return None
    FUNNEL["1_wick"] += 1
    if d[a] > -p.delta_z * s[a]:
        return None
    FUNNEL["2_delta"] += 1
    if p.poc_third and poc[a] > l[a] + ra / 3:
        return None
    FUNNEL["3_poc_extreme"] += 1
    if not (c[b] > o[b] and d[b] > 0 and l[b] >= l[a]):
        return None
    FUNNEL["4_reversal_bar"] += 1
    if not (l[j] > l[a] and d[j] > 0 and l[j] < c[b]):
        return None
    FUNNEL["5_seller_failure"] += 1
    sl = int(np.argmin(l[:a]))
    sh = float(np.max(h[sl:a]))
    rng = sh - l[sl]
    if p.require_fib:
        if rng < p.min_swing_pts:
            return None
        lvl_lo, lvl_hi = sh - p.fib_hi * rng, sh - p.fib_lo * rng
        if not (lvl_lo <= l[a] <= lvl_hi):
            return None
    FUNNEL["6_fib_zone"] += 1
    if p.require_outside_value and not (l[a] < ctx["val"]):
        return None
    FUNNEL["7_outside_value"] += 1
    entry = float(c[j])
    stop = float(l[a] - p.stop_buffer_ticks * p.tick)
    risk = entry - stop
    if risk <= 0 or risk > p.max_risk_pts:
        return None
    FUNNEL["8_risk_ok"] += 1
    cands = [sh, ctx["poc"], ctx["vah"]] + list(ctx.get("extra", []))
    ok = [x for x in cands if x > entry and (x - entry) / risk >= p.min_rr]
    if not ok:
        return None
    FUNNEL["9_target_rr_ok"] += 1
    return dict(entry=entry, stop=stop, target=float(min(ok)), risk=risk)


# ------------------------------------------------------------------ simulation

def _run_day(win, j0, js, ctxs, sides, p):
    """win: bars (prior session open -> cutoff). js: tradable positions. Returns trade dicts."""
    views = {1: _view(win, 1), -1: _view(win, -1)}
    ts = win.index
    trades, pos, n, consec = [], None, 0, 0
    for j in js:
        if pos is not None and pos["j"] < j:
            m, s = views[pos["side"]], pos["side"]
            h, l, o, c = m["h"][j], m["l"][j], m["o"][j], m["c"][j]
            exit_px = reason = None
            if o <= pos["stop"]:
                exit_px, reason = o, "stop_gap"
            elif l <= pos["stop"]:
                exit_px, reason = pos["stop"], "stop"
            elif h >= pos["target"]:
                exit_px, reason = pos["target"], "target"
            elif j == js[-1]:
                exit_px, reason = c, "time"
            else:
                if h >= pos["entry"] + p.be_after_r * pos["risk"]:
                    pos["stop"] = max(pos["stop"], pos["entry"])
            if exit_px is not None:
                gross = (exit_px - pos["entry"]) / pos["risk"]
                net = (exit_px - pos["entry"] - p.cost_pts) / pos["risk"]
                trades.append(dict(
                    date=ts[j].date(), side="long" if s == 1 else "short",
                    entry_ts=ts[pos["j"]], exit_ts=ts[j],
                    entry=s * pos["entry"], stop0=s * pos["stop0"], target=s * pos["target"],
                    exit=s * exit_px, risk_pts=pos["risk"], reason=reason,
                    r_gross=gross, r_net=net))
                n += 1
                consec = consec + 1 if net < -0.05 else 0
                pos = None
        if pos is None and n < p.max_trades and consec < p.max_consec_losses and j < js[-1]:
            for s in sides:
                sig = _detect(views[s], j, j0, ctxs[s], p)
                if sig:
                    pos = dict(side=s, j=j, entry=sig["entry"], stop=sig["stop"],
                               stop0=sig["stop"], target=sig["target"], risk=sig["risk"])
                    break
    return trades


def run_backtest(trades_raw: pd.DataFrame, p: Params | None = None,
                 gex_by_date: dict | None = None, ohlcv1m: pd.DataFrame | None = None,
                 bars: pd.DataFrame | None = None):
    """bars: optional precomputed 5m footprint bars (from make_bars_raw, concatenated across days).
    When given, trades_raw may be None, but ohlcv1m is then required for session profiles."""
    p = p or Params()
    if bars is None:
        t = normalize_trades(trades_raw)
        bars = make_bars(t, p)
    else:
        t = None
        bars = add_dstd(bars.sort_index().copy(), p)
    if ohlcv1m is not None:
        m1 = normalize_ohlcv(ohlcv1m)
        prof = profiles_from_1m(m1, p)
        prior_bars = bars_from_1m(m1, p)
    else:
        prof, prior_bars = session_profiles(t, p), None
    dates = list(prof.index)
    trade_dates = set(bars.index.date)
    tf = pd.Timedelta(p.tf)
    out = []
    FUNNEL.clear()
    for k in range(2, len(dates)):
        d = dates[k]
        FUNNEL["days_total"] += 1
        if d not in trade_dates:
            continue
        p1, p2 = prof.loc[dates[k - 1]], prof.loc[dates[k - 2]]
        if p1.val > p2.val and p1.vah > p2.vah:
            regime = "up"
        elif p1.val < p2.val and p1.vah < p2.vah:
            regime = "down"
        else:
            regime = "sideways"
        FUNNEL[f"days_regime_{regime}"] += 1
        sides = []
        if p.direction in ("long", "both") and (regime == "up" or not p.require_regime):
            sides.append(1)
        if p.direction in ("short", "both") and (regime == "down" or not p.require_regime):
            sides.append(-1)
        gex = (gex_by_date or {}).get(d)
        if p.gex_filter and (gex is None or gex.regime != p.gex_filter):
            continue
        if not sides:
            continue
        start = pd.Timestamp(f"{dates[k - 1]} {p.open_time}", tz=ET)
        open_dt = pd.Timestamp(f"{d} {p.open_time}", tz=ET)
        cut_dt = pd.Timestamp(f"{d} {p.cutoff_time}", tz=ET)
        if prior_bars is not None:
            pb = prior_bars.loc[start:pd.Timestamp(f"{dates[k - 1]} 16:00", tz=ET)]
            win = pd.concat([pb, bars.loc[open_dt:cut_dt]])
        else:
            win = bars.loc[start:cut_dt]
        if len(win) < 10:
            continue
        idx = win.index
        mask = (idx >= open_dt) & (idx + tf <= cut_dt)
        js = np.where(mask)[0]
        if len(js) < 4:
            continue
        FUNNEL["days_tradable"] += 1
        ctxs = {
            1: dict(val=p1.val, vah=p1.vah, poc=p1.poc, extra=[]),
            -1: dict(val=-p1.vah, vah=-p1.val, poc=-p1.poc, extra=[]),
        }
        if p.use_gex_targets and gex is not None:
            ctxs[1]["extra"] = [gex.call_wall]
            ctxs[-1]["extra"] = [-gex.put_wall]
        for tr in _run_day(win, int(js[0]), js, ctxs, sides, p):
            tr["regime"] = regime
            out.append(tr)
    return pd.DataFrame(out)


def stats(tr: pd.DataFrame) -> dict:
    if tr is None or len(tr) == 0:
        return dict(n=0)
    r = tr["r_net"]
    wins, losses = r[r > 0], r[r <= 0]
    eq = r.cumsum()
    return dict(
        n=len(r), win_rate=float((r > 0).mean()), avg_r=float(r.mean()),
        avg_win=float(wins.mean()) if len(wins) else 0.0,
        avg_loss=float(losses.mean()) if len(losses) else 0.0,
        profit_factor=float(wins.sum() / -losses.sum()) if losses.sum() < 0 else float("inf"),
        total_r=float(r.sum()), max_dd_r=float((eq.cummax() - eq).max()),
        days_traded=int(tr["date"].nunique()),
    )


if __name__ == "__main__":
    path = sys.argv[1]
    raw = pd.read_parquet(path) if path.endswith(".parquet") else pd.read_csv(path)
    tr = run_backtest(raw, Params())
    print(stats(tr))
    tr.to_csv("trades_out.csv", index=False)
