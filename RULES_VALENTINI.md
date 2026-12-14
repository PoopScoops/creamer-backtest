# Valentini rules, primary source (IQCapital interview, video HUYBdYnXUNc, his own words)
Model "machine gun" (NQ only, trend-following only, built ~6 months, 3 yrs data validation + 3 mo live):
- Direction: value-area migration per candle (per-candle volume profile; POC higher/lower than prior candle), confirmed by delta and candle colour.
- "Nasdaq effort" (proprietary): imbalance + absorption + aggression + path of least resistance; uses large-order (MBO) signature. Needs MBO data. NOT testable here.
- Long when value migrates up + buyer delta + pressure skewed up; stop below value area / candle; target 1:1 (sometimes 1:2); reload on each value shift.
- Filtered (value + effort agree): example 6 trades, 5 wins.
- Position mgmt: no partials (tested, hurts); risk to zero when opposite absorption/delta seen; trail below last aggression / below "effort boxes"; builds 3-4 rolling positions on drift days.
- Chop days: win rate 40-50% = breakeven. He says he would NOT automate it (discretionary management). Not a standalone strategy, a confluence study.
Testable at bar level: value migration (bar POC), delta, candle colour, 1:1 / 1:2, trail. Not testable: effort model, MBO, discretionary risk-to-zero.
# Result (valentini.py, valentini2.py; MNQ 116 days, true delta first 90 min; 72 + 9 configs)
Fixed-target grid: best avgR ~ +0.08 (n~150-250), dev>0 33%, test>0 47%, both>0 25%. Trailing variant: -0.05..+0.08. No config near CHARTER (+0.15R, CI>0). Approximation only.
