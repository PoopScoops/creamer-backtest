"""Naive GEX calculator.

Naive convention: dealers are long calls and short puts, so
  net_gex(strike) = sum over contracts of  sign * gamma * OI * 100 * spot^2 * 0.01
with sign = +1 for calls, -1 for puts. Result is dollars of delta per 1% move.

Input: a DataFrame with columns
  strike, expiry (date or datetime), cp ('C'/'P'), oi, iv (decimal, e.g. 0.22)
plus spot and an 'asof' timestamp. Gamma is Black-Scholes (r, q configurable).

Typical use for NQ levels: compute on QQQ, then convert with
  nq_level = qqq_level * (nq_price / qqq_price)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

SQRT_2PI = math.sqrt(2.0 * math.pi)


def bs_gamma(spot, strike, t_years, iv, r=0.04, q=0.0):
    """Black-Scholes gamma, vectorised. Returns 0 where inputs are invalid."""
    spot = np.asarray(spot, dtype=float)
    strike = np.asarray(strike, dtype=float)
    t = np.asarray(t_years, dtype=float)
    iv = np.asarray(iv, dtype=float)
    ok = (t > 0) & (iv > 0) & (strike > 0) & (spot > 0)
    out = np.zeros(np.broadcast(spot, strike, t, iv).shape)
    with np.errstate(all="ignore"):
        d1 = (np.log(spot / strike) + (r - q + 0.5 * iv**2) * t) / (iv * np.sqrt(t))
        pdf = np.exp(-0.5 * d1**2) / SQRT_2PI
        g = np.exp(-q * t) * pdf / (spot * iv * np.sqrt(t))
    return np.where(ok, g, out)


def per_strike_gex(chain: pd.DataFrame, spot: float, asof, r=0.04, q=0.0,
                   expiry_filter: str = "all") -> pd.DataFrame:
    """Return per-strike call/put/net GEX.

    expiry_filter: 'all' | '0dte' (expiry == asof date)
    Expiring-today options get a floor of 1/365 yr so gamma is finite.
    """
    df = chain.copy()
    asof = pd.Timestamp(asof)
    exp = pd.to_datetime(df["expiry"])
    if expiry_filter == "0dte":
        df = df[exp.dt.date == asof.date()]
        exp = pd.to_datetime(df["expiry"])
    # expiry at 16:00 ET close
    exp_ts = exp.dt.normalize() + pd.Timedelta(hours=16)
    if asof.tzinfo is not None:
        exp_ts = exp_ts.dt.tz_localize(asof.tzinfo)
    t = ((exp_ts - asof).dt.total_seconds() / (365.0 * 86400)).clip(lower=1 / 365)
    gamma = bs_gamma(spot, df["strike"].values, t.values, df["iv"].values, r, q)
    sign = np.where(df["cp"].str.upper().str.startswith("C"), 1.0, -1.0)
    gex = sign * gamma * df["oi"].values * 100.0 * spot**2 * 0.01
    df = df.assign(gex=gex)
    piv = df.pivot_table(index="strike", columns=df["cp"].str.upper().str[0],
                         values="gex", aggfunc="sum", fill_value=0.0)
    for c in ("C", "P"):
        if c not in piv:
            piv[c] = 0.0
    out = pd.DataFrame({"call_gex": piv["C"], "put_gex": piv["P"]})
    out["net_gex"] = out["call_gex"] + out["put_gex"]
    out["abs_gex"] = out["call_gex"].abs() + out["put_gex"].abs()
    return out.sort_index()


def gamma_flip(chain: pd.DataFrame, spot: float, asof, r=0.04, q=0.0,
               expiry_filter="all", span=0.10, steps=81):
    """Spot level where total net GEX crosses zero (scan spot +/- span).

    Recomputes gamma at each hypothetical spot. Returns None if no crossing.
    """
    grid = np.linspace(spot * (1 - span), spot * (1 + span), steps)
    totals = []
    for s in grid:
        totals.append(per_strike_gex(chain, s, asof, r, q, expiry_filter)["net_gex"].sum())
    totals = np.array(totals)
    sign = np.sign(totals)
    idx = np.where(np.diff(sign) != 0)[0]
    if len(idx) == 0:
        return None
    # choose the crossing closest to spot
    best = min(idx, key=lambda i: abs(grid[i] - spot))
    x0, x1, y0, y1 = grid[best], grid[best + 1], totals[best], totals[best + 1]
    return float(x0 - y0 * (x1 - x0) / (y1 - y0))


@dataclass
class GexLevels:
    spot: float
    regime: str            # 'positive' | 'negative' (net GEX sign at spot)
    net_gex_total: float
    call_wall: float       # strike with max positive net GEX
    put_wall: float        # strike with most negative net GEX
    flip: float | None     # gamma flip price (None if no crossing in scan)

    def scaled(self, ratio: float) -> "GexLevels":
        """Convert QQQ levels to NQ levels: ratio = nq_price / qqq_price."""
        return GexLevels(self.spot * ratio, self.regime, self.net_gex_total,
                         self.call_wall * ratio, self.put_wall * ratio,
                         None if self.flip is None else self.flip * ratio)


def compute_levels(chain: pd.DataFrame, spot: float, asof, r=0.04, q=0.0,
                   expiry_filter="all") -> GexLevels:
    ps = per_strike_gex(chain, spot, asof, r, q, expiry_filter)
    total = float(ps["net_gex"].sum())
    return GexLevels(
        spot=spot,
        regime="positive" if total >= 0 else "negative",
        net_gex_total=total,
        call_wall=float(ps["net_gex"].idxmax()),
        put_wall=float(ps["net_gex"].idxmin()),
        flip=gamma_flip(chain, spot, asof, r, q, expiry_filter),
    )


if __name__ == "__main__":
    # smoke test on a synthetic chain
    rng = np.random.default_rng(0)
    spot = 500.0
    strikes = np.arange(450, 551, 5.0)
    rows = []
    for k in strikes:
        for cp in ("C", "P"):
            rows.append(dict(strike=k, expiry="2026-12-18", cp=cp,
                             oi=int(rng.integers(500, 5000) * math.exp(-((k - spot) / 25) ** 2)),
                             iv=0.20 + 0.0004 * abs(k - spot)))
    chain = pd.DataFrame(rows)
    lv = compute_levels(chain, spot, "2026-12-14 08:00")
    print(lv)
    print(lv.scaled(41.0))
