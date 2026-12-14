"""Backtest v2: rebuilt from RULES.md (sequence-based entry, overnight data, 20k volume filter).

Rule-sheet items implemented (see RULES.md for sources):
  * First 90 min of NY (09:30-11:00), max 2 trades, stop after 2 consecutive losses.
  * Skip entries when the entry bar's volume is below 20,000 MNQ contracts (5m).
  * Discount = bar low below a value-area low (prior RTH and/or overnight); premium mirror for shorts.
  * Fib retrace 0.705 / 0.886 of a swing leg: absorption bar must reach the 0.705 level and no bar may
    CLOSE beyond 0.886 before entry.
  * Sequence: absorption bar A (wick + negative delta) -> bullish recovery bar B -> a seller attempt C that
    holds above A's low -> bullish flip bar D (entry at D's close). Not required to be adjacent.
  * Stop just beyond A's low; target = nearest swing high / POC / VAH / prior or overnight high that gives
    at least min_rr; move to breakeven after +be_after_r; time exit at 11:00.

NOT stated by any source, so these are my assumptions (all adjustable in P2): which swing leg
(swing_mode: zigzag / overnight / prior_rth), zigzag size, wick/delta/POC thresholds, max bars between
A and D, stop buffer, breakeven trigger.

Short side = mirror (negate prices) so one code path serves both.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

import numpy as np
import pandas as pd

import backtest as bt1

ET = bt1.ET
FUN: Counter = Counter()


@dataclass
class P2:
    tf: str = "5min"
    tick: float = 0.25
    va_pct: float = 0.70
    open_time: str = "09:30"
    cutoff_time: str = "11:00"
    swing_mode: str = "zigzag"        # zigzag | overnight | prior_rth
    zz_pts: float = 100.0             # assumption: minimum leg size / zigzag reversal, index points
    regime: str = "off"               # on = require value migration in trade direction | off
    direction: str = "both"
    wick_min: float = 0.25            # assumption
    delta_z: float = 0.5              # assumption: delta <= -z * RMS delta
    delta_window: int = 78
    poc_frac: float = 0.5             # assumption: bar POC in the lowest 50% of the bar
    fib_lo: float = 0.705             # his
    fib_hi: float = 0.886             # his
    require_discount: bool = True     # his
    value_ref: str = "either"         # either | both: which value areas define "below value"
    max_seq: int = 8                  # assumption: bars from A to D
    require_delta_flip: bool = True   # B and D need positive delta
    vol_min: float = 20000.0          # his (MNQ per 5m bar)
    stop_buffer_ticks: int = 2        # assumption
    min_rr: float = 1.0               # his: generally avoids under 1R
    be_after_r: float = 1.0           # assumption
    max_trades: int = 2               # his
    max_consec_losses: int = 2        # his
    cost_pts: float = 0.5             # assumption: round-trip slippage + fees
    require_fib: bool = True
    rr_fixed: float = 0.0             # >0: fixed R target instead of swing/POC targets
    trail_r: float = 0.0              # >0: after +1R trail stop to (high - trail_r*risk)


# ----------------------------------------------------------------------------- data

def _to5(df: pd.DataFrame, tf: str) -> pd.DataFrame:
    g = df.groupby(df["ts"].dt.floor(tf))
    out = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                close=("close", "last"), volume=("volume", "sum"))
    out.index.name = "bar"
    for k in ("delta", "poc", "dstd"):
        out[k] = np.nan
    return out


def build_days(bars_trade: pd.DataFrame, m1_rth: pd.DataFrame, on1m: pd.DataFrame, p: P2) -> list:
    m1 = bt1.normalize_ohlcv(m1_rth)
    on = bt1.normalize_ohlcv(on1m)
    bars = bt1.add_dstd(bars_trade.sort_index().copy(), p)
    prof = bt1.profiles_from_1m(m1, p)
    tod = m1["ts"].dt.strftime("%H:%M")
    rth = m1[(tod >= p.open_time) & (tod < "16:00")]
    rth5 = _to5(rth, p.tf)
    # overnight: label each bar with the trading day whose open it precedes
    on["label"] = (on["ts"] + pd.Timedelta(hours=6)).dt.date
    on_prof, on5 = {}, {}
    for d, g in on.groupby("label"):
        px, vol = bt1._spread(g, p.tick)
        va = bt1.value_area(px, vol, p.va_pct)
        if va:
            va.update(high=float(g["high"].max()), low=float(g["low"].min()))
            on_prof[d] = va
            on5[d] = _to5(g, p.tf)
    dates = list(prof.index)
    trade_days = set(bars.index.date)
    tf = pd.Timedelta(p.tf)
    days = []
    for k in range(2, len(dates)):
        d, prev = dates[k], dates[k - 1]
        if d not in trade_days or d not in on_prof:
            continue
        p1, p2 = prof.loc[prev], prof.loc[dates[k - 2]]
        reg = ("up" if (p1.val > p2.val and p1.vah > p2.vah)
               else "down" if (p1.val < p2.val and p1.vah < p2.vah) else "sideways")
        open_dt = pd.Timestamp(f"{d} {p.open_time}", tz=ET)
        cut_dt = pd.Timestamp(f"{d} {p.cutoff_time}", tz=ET)
        pb = rth5.loc[pd.Timestamp(f"{prev} {p.open_time}", tz=ET):pd.Timestamp(f"{prev} 16:00", tz=ET)]
        pb = pb[pb.index < pd.Timestamp(f"{prev} 16:00", tz=ET)]
        ob = on5[d]
        tb = bars.loc[open_dt:cut_dt]
        tb = tb[(tb.index >= open_dt) & (tb.index + tf <= cut_dt)]
        if len(tb) < 6 or len(pb) < 10 or len(ob) < 10:
            continue
        win = pd.concat([pb, ob, tb])
        win = win[~win.index.duplicated()].sort_index()
        i_on = int(win.index.searchsorted(ob.index[0]))
        j0 = int(win.index.searchsorted(tb.index[0]))
        days.append(dict(date=d, win=win, i_on=i_on, j0=j0, regime=reg,
                         prior=p1.to_dict(), on=on_prof[d]))
    return days


# ----------------------------------------------------------------------------- swing / signal

def _zigzag(h, l, n, T):
    piv, trend = [], 0
    hi_i = lo_i = 0
    for i in range(1, n):
        if h[i] > h[hi_i]:
            hi_i = i
        if l[i] < l[lo_i]:
            lo_i = i
        if trend >= 0 and h[hi_i] - l[i] >= T:
            piv.append((hi_i, "H"))
            trend, lo_i = -1, i
        elif trend <= 0 and h[i] - l[lo_i] >= T:
            piv.append((lo_i, "L"))
            trend, hi_i = 1, i
    return piv


def _leg(h, l, a, p: P2, i_on: int):
    """Most recent up-leg (L index, H index) before bar a, in (mirrored) long space."""
    if p.swing_mode in ("overnight", "prior_rth"):
        s = i_on if p.swing_mode == "overnight" else 0
        if a - s < 3:
            return None
        hi = s + int(np.argmax(h[s:a]))
        lo = s + int(np.argmin(l[s:hi + 1]))
    else:
        piv = _zigzag(h, l, a, p.zz_pts)
        if not piv:
            return None
        idx, typ = piv[-1]
        if typ == "L":
            lo = idx
            hi = lo + int(np.argmax(h[lo:a]))
        else:
            hi = idx
            prior_l = [q for q in piv[:-1] if q[1] == "L"]
            if not prior_l:
                return None
            lo = prior_l[-1][0]
    if hi <= lo or h[hi] - l[lo] < p.zz_pts:
        return None
    return lo, hi


def _detect(m, vol, j, j0, i_on, ctx, p: P2):
    o, h, l, c, d, poc, s = (m[k] for k in ("o", "h", "l", "c", "d", "poc", "s"))
    if not (c[j] > o[j] and (d[j] > 0 or not p.require_delta_flip)):
        return None
    if vol[j] < p.vol_min:
        return None
    FUN["D_bar_ok"] += 1
    for a in range(j - 3, max(j - p.max_seq, j0) - 1, -1):
        ra = h[a] - l[a]
        if ra <= 0 or np.isnan(s[a]):
            continue
        if (min(o[a], c[a]) - l[a]) / ra < p.wick_min:
            continue
        if d[a] > -p.delta_z * s[a]:
            continue
        if poc[a] > l[a] + ra * p.poc_frac:
            continue
        FUN["A_absorption"] += 1
        if np.min(l[a + 1:j + 1]) <= l[a]:
            continue
        thr = ctx["either"] if p.value_ref == "either" else ctx["both"]
        if p.require_discount and not (l[a] < thr):
            continue
        FUN["A_in_discount"] += 1
        hi = None
        if p.require_fib or p.rr_fixed <= 0:
            leg = _leg(h, l, a, p, i_on)
            if leg is None and p.require_fib:
                continue
            if leg is not None:
                lo, hi = leg
                R = h[hi] - l[lo]
                lvl_hi, lvl_lo = h[hi] - p.fib_lo * R, h[hi] - p.fib_hi * R
                if p.require_fib and (not (l[a] <= lvl_hi) or np.min(c[a:j + 1]) < lvl_lo):
                    continue
        FUN["A_in_fib_zone"] += 1
        b = next((x for x in range(a + 1, j) if c[x] > o[x] and (d[x] > 0 or not p.require_delta_flip)), None)
        if b is None:
            continue
        cc = next((x for x in range(b + 1, j) if (c[x] < o[x] or d[x] < 0)), None)
        if cc is None:
            continue
        FUN["ABC_sequence"] += 1
        entry = float(c[j])
        stop = float(l[a] - p.stop_buffer_ticks * p.tick)
        risk = entry - stop
        if risk <= 0:
            continue
        if p.rr_fixed > 0:
            FUN["target_ok"] += 1
            return dict(entry=entry, stop=stop, target=entry + p.rr_fixed * risk, risk=risk)
        cands = ([float(h[hi])] if hi is not None else []) + list(ctx["targets"])
        ok = [x for x in cands if x > entry and (x - entry) / risk >= p.min_rr]
        if not ok:
            continue
        FUN["target_ok"] += 1
        return dict(entry=entry, stop=stop, target=float(min(ok)), risk=risk)
    return None


def _view(win: pd.DataFrame, sgn: int):
    m = bt1._view(win, sgn)
    return m, win["volume"].values


def run_config(days: list, p: P2) -> pd.DataFrame:
    FUN.clear()
    out = []
    tfx = pd.Timedelta(p.tf)
    for dd in days:
        reg = dd["regime"]
        sides = []
        if p.direction in ("long", "both") and (p.regime == "off" or reg == "up"):
            sides.append(1)
        if p.direction in ("short", "both") and (p.regime == "off" or reg == "down"):
            sides.append(-1)
        if not sides:
            continue
        FUN["days_tradable"] += 1
        pr, on = dd["prior"], dd["on"]
        ctxs = {
            1: dict(either=max(pr["val"], on["val"]), both=min(pr["val"], on["val"]),
                    targets=[pr["poc"], pr["vah"], pr["high"], on["poc"], on["vah"], on["high"]]),
            -1: dict(either=-min(pr["vah"], on["vah"]), both=-max(pr["vah"], on["vah"]),
                     targets=[-pr["poc"], -pr["val"], -pr["low"], -on["poc"], -on["val"], -on["low"]]),
        }
        win, j0, i_on = dd["win"], dd["j0"], dd["i_on"]
        views = {s: _view(win, s) for s in (1, -1)}
        ts = win.index
        js = list(range(j0, len(win)))
        pos, n, consec = None, 0, 0
        for j in js:
            if pos is not None and pos["j"] < j:
                s = pos["side"]
                m = views[s][0]
                h, l, o, c = m["h"][j], m["l"][j], m["o"][j], m["c"][j]
                px = why = None
                if o <= pos["stop"]:
                    px, why = o, "stop_gap"
                elif l <= pos["stop"]:
                    px, why = pos["stop"], "stop"
                elif h >= pos["target"]:
                    px, why = pos["target"], "target"
                elif j == js[-1]:
                    px, why = c, "time"
                elif h >= pos["entry"] + p.be_after_r * pos["risk"]:
                    pos["stop"] = max(pos["stop"], pos["entry"])
                    if p.trail_r > 0:
                        pos["stop"] = max(pos["stop"], h - p.trail_r * pos["risk"])
                if px is not None:
                    net = (px - pos["entry"] - p.cost_pts) / pos["risk"]
                    out.append(dict(date=dd["date"], side="long" if s == 1 else "short",
                                    entry_ts=ts[pos["j"]], exit_ts=ts[j], entry=s * pos["entry"],
                                    stop0=s * pos["stop0"], target=s * pos["target"], exit=s * px,
                                    risk_pts=pos["risk"], reason=why, regime=reg,
                                    r_gross=(px - pos["entry"]) / pos["risk"], r_net=net))
                    n += 1
                    consec = consec + 1 if net < -0.05 else 0
                    pos = None
            if pos is None and n < p.max_trades and consec < p.max_consec_losses and j < js[-1]:
                for s in sides:
                    m, vol = views[s]
                    sig = _detect(m, vol, j, j0, i_on, ctxs[s], p)
                    if sig:
                        pos = dict(side=s, j=j, entry=sig["entry"], stop=sig["stop"], stop0=sig["stop"],
                                   target=sig["target"], risk=sig["risk"])
                        break
    return pd.DataFrame(out)
