# Frozen candidate: delta divergence at lows (exploratory, not Creamer-faithful)
MNQ 5m footprint bars, 09:30-11:00 ET. Mirror for shorts (negate prices).
Signal bar j: close > open, delta > 0, bar volume >= 20,000, and its low is below the lows of the prior 6 bars (k=6).
Entry: close of j. Stop: low of j minus 0.5 pt. Risk must be 8-120 pts. Target: 2R. No breakeven, no trail.
Exit: stop, target, or 11:00 close. Max 2 trades/day, stop after 2 consecutive losses, one position at a time. Cost 0.5 pt.
Result, 116 days (Jul-Dec 2026): n=104, win 43%, avgR +0.21, PF 1.43; dev +0.15 / test +0.31; bootstrap 95% CI -0.03..+0.46.
Chosen from 792 configs, so treat as a hypothesis. Extra Creamer location filters (below value, below POC, regime) did not help.
Quartile splits by delta size/wick/risk/volume/time are within noise (~30 trades each, SE ~0.4R); do not tune further on this sample.
