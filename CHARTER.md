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
