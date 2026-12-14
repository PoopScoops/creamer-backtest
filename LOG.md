# LOG
- 2026-12-13 19:10 charter created; baseline = FROZEN_RULES.md (delta_div k=6)
- 19:25 Block1 price-only full-RTH (sweep/va_reject/vwap_pb/orb), 144 configs: dev>0 24%, test>0 28%; best va_reject dev +.15 test -.04. Nothing generalizes. Delta_div remains only candidate.
- 19:50 Research re-check (videohighlight summary, PulseFlow): no new rules; still unstated: stop buffer, BE, trail, 2nd-attempt definition, hard stop time.
- Block2 faithful sequence (no fib/discount), 160 configs: dev>0 100% of n>=30 but test>0 0% (dev +.21 -> test -.3). Overfit/decay: by quarter +.33,+.14,-.18,-.31. NOT usable.
- Block3 delta_div by chronological quarter (k6 rr2): -.14,+.32,+.29,+.44 (n 30,21,27,26). First quarter negative.
- Vol-regime proxy: delta_div better when prior-day range low (+.40 vs +.06, n~35 per bucket; within noise). Consistent with 'positive gamma dampens' idea, unproven.
- Walk-forward selection (expanding, 4 folds, grid k/rr/BE): pooled OOS n=38 avgR +.146 win .37. Positive, small, not significant.
- STATUS: nothing meets 'found' bar (needs test n>=60). Sample limit (116 days) is binding. Still candidate: delta_div k5-6 rr2.
- 20:15 Block4 exit variants on delta_div k5 (BE, trails, wider stops, rr2-6, long/short): avgR +.15..+.31 in all; Q1 (Jul-Aug) negative in every variant (-.13..-.36), Q2-Q4 positive in all. Both sides positive (long +.155, short +.17 at rr2). Edge not exit-specific.
- Q1 vs rest: no simple regime explanation (vol/drift differ but Q4 high-vol & -drift is positive). Q1 weakness unexplained.
- Best so far: rr3 + 25% wider stop: n=106 avgR +.31 PF 1.66 (chosen post hoc; treat as optimistic). Still below 'found' bar (test n>=60 impossible on 116d).
- 20:45 Block5-7 NEW LEAD "dd_strong": MNQ 5m, 09:30-11:00, bar makes new k-bar low, closes up, delta >= z*RMS(delta,78 bars), vol>=20k; stop bar low -0.5; target 2R; max2/day.
  Plateau (not spike): k 3-6 x z .25-.75 all positive on dev AND test (+.2..+.9R). Center k5 z.5 rr2: n=80 win 52% avgR +.49 PF 2.17 sumR 39; quarters +.05,+1.04,+.63,+.49; every month >0; shorts +.66 longs +.38.
  Cost +4pt/trade still +.40R. Day bootstrap 95% CI [+.18,+.82], P(<=0)=.1%. Nulls: wrong-way -.16R, strong-delta-not-at-low -.04R, plain new-low bull bar +.06R.
  Caveat: ~900 configs tried overall; k=8 fails on test (-.05). Permutation test (shuffle delta within day, rerun grid) running -> perm.py.
- 21:10 Permutation (shuffle delta within day, rerun 40-config dd_strong grid, 149 perms): perm best-of-grid median +.39 p95 +.68; real best +.71 -> p=.033; mean-over-configs real +.42 vs perm median +.24 -> p=.113. Takeaway: part of edge is price pattern (bull reversal bar at k-bar low, vol>=20k); delta strength adds the rest, borderline significant after selection.
- Walk-forward re-selection (expanding, picks from grid): 4 folds OOS n=32 avgR +.45 CI[-.08,1.02]; 6 folds n=32 +.32 CI[-.2,.86]. Positive, CI includes 0 (small n).
- 21:20 FROZEN_RULES v2 written (dd_strong). Frozen-at-40% spec k5 z.5 rr3 -> rest n=46 avgR +.74 PF 2.7.
- 21:35 Stress: delta RMS window 30-200 -> avgR +.45..+.54 (n 78-82); entering at NEXT bar open instead of signal close: rr2 +.51 PF 2.2, rr3 +.71 PF 2.6. Avg risk 54 pts (median 49) = ~$100/MNQ contract. 0.7 trades/day.
- 21:50 Tried to buy older (June 2026) unseen days: priced free via get_cost. Trades-only 90min costs $0.4-0.9/day; $3 buys 4 days, ~2 usable after delta-RMS warm-up. Not worth it; NOT purchased. More unseen data needs more Databento credit (~$0.55/day avg) or forward time. fetch_oos.py ready (no key in file).
- 22:10 FREE DATA SEARCH: GitHub search empty; huggingface/kaggle/stooq/nasdaq-data blocked by proxy; zenodo/HF hits were equities IEX / BTC only. No free NQ tick/delta source reachable.
- Delta PROXY from 1m bars (sum of volume*sign(close-open) per 5m bar): corr .77 with true tick delta (2124 bars).
- Proxy-delta dd_strong in tuned AM window (09:30-11:00): k5 z.5 n=87 avgR +.05 PF 1.08 (true delta: +.49). z.25 +.13, z.75 +.18. => most of the edge lives in TRUE tick delta, proxy loses it.
- Same rule on unseen time windows w/ proxy delta: 11:00-13:00 avgR -.12..-.32 (n 41-74); 13:00-16:00 -.03..-.28; all after 11:00 -.12..-.22 (n 63-103). Consistent with Creamer's own 'edge decays after first 90 min' but gives NO support for the setup.
- Success definition (items 2,4) NOT met; candidate not confirmed. Blocker: need more true-delta days (MNQ 5m footprint w/ delta) from a non-Databento source (e.g., AB's charting platform export), or more credit.
- 01:45 (check-in 1) Block9 decomposition of dd_strong k5 z.5 signals (n=83, no mgmt): proxy-agrees 74 trades +.50R vs 9 disagree +.11R (too few). By tercile: delta size lo +.34 / mid +.94 / hi +.11 (non-monotonic: extreme delta bars do worse), risk lo +.85 / mid +.11 / hi +.40. Terciles ~28 trades = noise. No new structure found. Still BLOCKED on more true-delta days (needs AB export or credit); nothing further to learn from the 116 days.
- 22:00 BTC (Binance USD-M aggTrades via data.binance.vision, user allowed host): 346 days 2025-01..12, true tick delta -> 5m bars (crypto_fetch.py).
  dd_strong (MNQ-declared k5 z.5, risk in bps) on BTC: US-open 09:30-11:00 ET gross avgR +.00 (n158); other sessions -.10..+.09; with 6bp round-trip cost -.24..-.6R. => the 'strong buyer delta at new low' mechanism does NOT generalize to BTC. Raises probability MNQ +.49R was luck/market-specific.
- 22:25 BTC 344 days, Creamer FAITHFUL rules (seq + discount + Fib .705/.886, swing/POC targets, zigzag 60bps, delta z.5): n=24 gross avgR -.01; 6bp cost -.17. No-fib/no-discount sequence: n=134 gross +.12 PF1.41 (~1 sigma), 6bp cost -.09. faithful+regime n=15 +.20 gross. Location filters (Fib/discount) do NOT add value on BTC. Nothing clears.
- Plan: fetch BTC 2023-2024 as DEV (730d), keep 2025 as untouched TEST (only declared MNQ-spec runs seen so far); systematic search on dev, evaluate on test per success definition.
- 23:10 BTC systematic search, DEV 2023-24 (731d) / TEST 2025 (346d), true delta, families dd_strong/mom/absorb2 x k{3,5,8} x z{.5,1} x rr{1,2,3}, US-open 90m only (54 configs): dev best gross +.19 (absorb2, n141) -> test -.03; share of configs positive after 3bp cost: dev 17%, test 8%; median test gross +.02. No edge survives. All-hours (16 blocks/day) run in progress.
