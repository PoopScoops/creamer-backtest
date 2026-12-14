# Overnight charter (from AB, 2026-12-13)
Goal: keep testing until a Creamer-style setup (or derivative) holds up on days it was NOT tuned on, or the usage limit is hit.
Do not stop to report milestones. Do not stop because a result is "plausible" or because the sample is "small": keep widening
the search (full-session 1m data, other setups at his levels, exit styles, more research on his rules) with proper discipline.
Discipline: dev = first 60% of days, test = last 40%. Count every config tried. Walk-forward where possible. Report selection effect.
"Found" = positive net expectancy on test AND on walk-forward folds, n>=60 trades, survives +1pt extra cost, beats null versions.
Hard rules: NO Databento spending. API key never in files/repo. No data files in git. Terse reporting.
Each work block: read CHARTER.md and LOG.md, do the next experiments, append results to LOG.md, commit+push.

## Update 21:20
Candidate found: see FROZEN_RULES.md (dd_strong). Remaining work blocks: (1) stress tests: delta RMS window 40/78/120, entry-at-next-open, 2-tick slippage on stop, time-of-day halves;
(2) combine with GEX-proxy (low prior-day range) and Creamer location filters ONLY as reported add-ons, no re-tuning; (3) write forward-test script for new days. No Databento spend without AB's OK.

## SUCCESS DEFINITION (set 20:40, before further testing) - ALL on data not used for selection
1 net avgR>=+0.15 after costs AND still >0 with +1pt extra slippage; PF>=1.3
2 >=60 OOS trades; day-bootstrap 95% CI lower bound >0
3 >=3 of 4 chronological blocks positive; no month >40% of total profit; not driven by one trade
4 selection-adjusted p<0.05 (permutation/shuffle test over every config tried)
5 null versions (wrong-way, random timing) lose or ~0
6 positive when entering next-bar open; >=0.3 trades/day; sane max drawdown/losing streak
7 plateau: neighboring settings also work
Rules: NO Databento spend (credit cap is final). Find free data elsewhere (GitHub/PyPI allowlisted; no Yahoo).
