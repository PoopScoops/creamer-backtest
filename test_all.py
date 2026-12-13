"""Synthetic-data tests. Passing means the code runs and obeys its own rules, NOT that the strategy works."""
import math

import numpy as np
import pandas as pd

import gex
from backtest import Params, make_bars, normalize_trades, run_backtest, stats, value_area

ET = "America/New_York"


def synth_ticks(days=40, seed=1, tick=0.25):
    rng = np.random.default_rng(seed)
    rows = []
    price = 25000.0
    drift = 0.0
    for d in pd.bdate_range("2026-09-01", periods=days):
        if rng.random() < 0.4:
            drift = rng.choice([-1, 1]) * rng.uniform(0.2, 0.6)
        t0 = pd.Timestamp(f"{d.date()} 09:30", tz=ET)
        n = 78 * 60
        steps = rng.normal(drift * 0.02, 1.0, n)
        steps = np.round(steps / tick) * tick
        px = price + np.cumsum(steps)
        price = px[-1]
        ts = t0 + pd.to_timedelta(np.sort(rng.uniform(0, 390 * 60, n)), unit="s")
        move = np.diff(px, prepend=px[0])
        side = np.where(move > 0, "B", np.where(move < 0, "A", np.where(rng.random(n) < .5, "B", "A")))
        flip = rng.random(n) < 0.25
        side = np.where(flip, np.where(side == "B", "A", "B"), side)
        rows.append(pd.DataFrame({"ts_event": ts.tz_convert("UTC"), "price": px,
                                  "size": rng.integers(1, 10, n), "side": side}))
    return pd.concat(rows, ignore_index=True)


def test_value_area():
    prices = [100, 101, 102, 103, 104, 105]
    sizes = [5, 10, 40, 30, 10, 5]          # total 100, POC 102
    va = value_area(prices, sizes, 0.70)
    assert va["poc"] == 102
    # two rows above POC (30+10=40) beat two below (5+10=15), so VA expands up: 40+40=80 >= 70
    assert (va["val"], va["vah"]) == (102, 104), va
    print("value_area ok", va)


def test_bars_delta():
    t = pd.DataFrame({"ts_event": pd.to_datetime(["2026-09-01 13:30:01", "2026-09-01 13:31:00",
                                                  "2026-09-01 13:36:00"], utc=True),
                      "price": [100.0, 100.25, 101.0], "size": [3, 2, 4], "side": ["B", "A", "B"]})
    b = make_bars(normalize_trades(t), Params())
    assert len(b) == 2
    assert b.iloc[0]["delta"] == 1 and b.iloc[0]["volume"] == 5 and b.iloc[0]["high"] == 100.25
    assert b.iloc[1]["delta"] == 4
    print("bars/delta ok")


def test_gex():
    rows = []
    spot = 500.0
    for k in range(480, 521, 5):
        rows.append(dict(strike=float(k), expiry="2026-12-18", cp="C", oi=1000, iv=0.2))
        rows.append(dict(strike=float(k), expiry="2026-12-18", cp="P", oi=3000 if k == 490 else 500, iv=0.2))
    chain = pd.DataFrame(rows)
    # gamma sanity: ATM gamma of 1y 20% vol option ~ 0.0398/spot*... compare to formula directly
    g = float(gex.bs_gamma(100, 100, 1.0, 0.2, r=0.0))
    assert abs(g - 0.019942) < 1e-4, g
    lv = gex.compute_levels(chain, spot, "2026-12-14 08:00")
    assert lv.put_wall == 490.0, lv            # most negative net GEX is where we stacked put OI
    ps = gex.per_strike_gex(chain, spot, "2026-12-14 08:00")
    assert math.isclose(ps["net_gex"].sum(), lv.net_gex_total)
    print("gex ok", lv)


def test_backtest_runs_and_obeys_rules():
    raw = synth_ticks()
    # loosened so the random walk produces trades; checks mechanics only
    p = Params(delta_z=0.3, wick_min=0.1, poc_third=False, require_fib=False,
               require_outside_value=False, require_regime=False, max_risk_pts=80)
    tr = run_backtest(raw, p)
    print("trades:", len(tr), stats(tr))
    assert len(tr) > 0, "no trades even with loosened params"
    assert tr.groupby("date").size().max() <= p.max_trades
    assert (tr["exit_ts"].dt.strftime("%H:%M") <= "11:00").all()
    long = tr[tr.side == "long"]
    short = tr[tr.side == "short"]
    assert (long["stop0"] < long["entry"]).all() and (long["target"] > long["entry"]).all()
    assert (short["stop0"] > short["entry"]).all() and (short["target"] < short["entry"]).all()
    # R arithmetic check on first trade
    r = tr.iloc[0]
    sgn = 1 if r.side == "long" else -1
    expect = (sgn * (r["exit"] - r["entry"]) - p.cost_pts) / r["risk_pts"]
    assert math.isclose(expect, r["r_net"], rel_tol=1e-9), (expect, r["r_net"])
    # target hits must be >= min_rr gross
    hit = tr[tr.reason == "target"]
    assert (hit["r_gross"] >= p.min_rr - 1e-9).all()
    print("backtest mechanics ok")
    # default (strict) params: should run without error, typically very few trades
    strict = run_backtest(raw, Params())
    print("strict params trades:", len(strict))


def test_hybrid_path():
    raw = synth_ticks()
    t = normalize_trades(raw)
    m1 = (t.groupby(t["ts"].dt.floor("1min"))
            .agg(open=("price", "first"), high=("price", "max"), low=("price", "min"),
                 close=("price", "last"), volume=("size", "sum")).reset_index().rename(columns={"ts": "ts_event"}))
    tod = raw["ts_event"].dt.tz_convert(ET).dt.strftime("%H:%M")
    open90 = raw[tod < "11:00"]
    p = Params(delta_z=0.3, wick_min=0.1, poc_third=False, require_fib=False,
               require_outside_value=False, require_regime=False, max_risk_pts=80)
    full = run_backtest(raw, p)
    hyb = run_backtest(open90, p, ohlcv1m=m1)
    print("full-tick trades:", len(full), "| hybrid trades:", len(hyb))
    assert len(hyb) > 0
    assert (hyb["exit_ts"].dt.strftime("%H:%M") <= "11:00").all()
    print("hybrid path ok")


if __name__ == "__main__":
    test_hybrid_path()
    test_value_area()
    test_bars_delta()
    test_gex()
    test_backtest_runs_and_obeys_rules()
    print("ALL OK")
