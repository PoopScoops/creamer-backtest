# LOG
- 2026-12-13 19:10 charter created; baseline = FROZEN_RULES.md (delta_div k=6)
- 19:25 Block1 price-only full-RTH (sweep/va_reject/vwap_pb/orb), 144 configs: dev>0 24%, test>0 28%; best va_reject dev +.15 test -.04. Nothing generalizes. Delta_div remains only candidate.
- 19:50 Research re-check (videohighlight summary, PulseFlow): no new rules; still unstated: stop buffer, BE, trail, 2nd-attempt definition, hard stop time.
- Block2 faithful sequence (no fib/discount), 160 configs: dev>0 100% of n>=30 but test>0 0% (dev +.21 -> test -.3). Overfit/decay: by quarter +.33,+.14,-.18,-.31. NOT usable.
- Block3 delta_div by chronological quarter (k6 rr2): -.14,+.32,+.29,+.44 (n 30,21,27,26). First quarter negative.
- Vol-regime proxy: delta_div better when prior-day range low (+.40 vs +.06, n~35 per bucket; within noise). Consistent with 'positive gamma dampens' idea, unproven.
- Walk-forward selection (expanding, 4 folds, grid k/rr/BE): pooled OOS n=38 avgR +.146 win .37. Positive, small, not significant.
- STATUS: nothing meets 'found' bar (needs test n>=60). Sample limit (116 days) is binding. Still candidate: delta_div k5-6 rr2.
