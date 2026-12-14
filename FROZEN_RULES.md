# Frozen candidate v2: "strong buyer delta at a new low" (exploratory; inspired by Creamer's absorption->buyer-shift idea, not his full rules)
MNQ, 5-minute footprint bars, entries 09:30-11:00 ET only. Shorts are the exact mirror.
Signal bar j (long): close > open; bar volume >= 20,000; low is below the lows of the prior 5 bars (k=5);
bar delta >= 0.5 x RMS(delta of prior 78 bars). Enter at the close of j.
Stop: low of j minus 0.5 pt (risk must be 8-120 pts). Target: 2R (3R variant below). Exit at stop, target or 11:00 close.
Max 2 trades/day, stop after 2 consecutive losses, one position at a time. Cost 0.5 pt round trip.
Results (116 days, Jul-Dec 2026): k5 z.5 rr2 n=80 win 52% avgR +0.49 PF 2.17; day-bootstrap 95% CI +0.18..+0.82; +4pt extra cost still +0.40R.
Plateau: all k 3-6 x z .25-.75 positive on dev AND test. Spec frozen on first 40% of days (k5 z.5 rr3) -> remaining 60%: n=46 avgR +0.74 PF 2.7.
Walk-forward re-selection OOS n=32 avgR +0.32..+0.45 (CI includes 0). Permutation test (shuffle delta): p~0.03 best config, p~0.11 grid mean.
Caveats: ~900 configs tried overall; k=8 fails on test; part of the edge is the price pattern alone; 116 days; fills assumed at bar close.
Next: forward test on new days (free) and/or older days (needs Databento credit approval; ~$4.65 left = ~10 days).
