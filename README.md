# creamer-backtest

Backtest of the order-flow process Chris Creamer (July 2026 Robbins Cup micro day trading winner) described in public interviews, on MNQ/NQ futures. The rules come from third-party write-ups and interview summaries, not an audited spec. His win rate (60-65%) and profit factor (~1.8) are self-reported.

## Process being tested
1. Environment: prior-session value area migrating up or down (daily proxy for his 1h/4h read). Sideways days are skipped.
2. Location: price outside the prior value area, inside the 70.5%-88.6% Fib retrace of the prior swing.
3. Confirmation (5m): absorption bar (wick, volume at the extreme, strongly opposite delta), then a reversal bar, a higher low, and a pullback that holds with delta flipping.
4. Execution: stop beyond the failure low, target at the nearest swing / POC / VAH giving at least 1.5R.
5. Risk: first 90 minutes of New York, max 2 trades per day, stop after 2 consecutive losses.

Thresholds marked "my choice" in `Params` (backtest.py) are interpretations, not his numbers.

## Files
- `backtest.py`: strategy and simulator. `Params` holds every setting.
- `gex.py`: naive GEX calculator (per-strike GEX, call wall, put wall, gamma flip). Not used in Phase 1.
- `fetch_hybrid.py`: Databento download under a hard dollar budget. Saves each day to disk.
- `test_all.py`: tests on synthetic data. They check mechanics only, not whether the strategy works.

## Data
Hybrid mode: tick trades for 09:30-11:00 ET (reduced to 5m footprint bars) plus 1-minute bars for the full session. The prior-session value area is approximated by spreading each 1-minute bar's volume evenly across its range.

Data files are not in the repo (`data/` is ignored). Never commit API keys. Set `DATABENTO_API_KEY` in the environment.

## Run
```
export DATABENTO_API_KEY=...
python fetch_hybrid.py --start YYYY-MM-DD --end YYYY-MM-DD --already-spent 0 --dry-run
python fetch_hybrid.py --start YYYY-MM-DD --end YYYY-MM-DD --already-spent 0
python fetch_hybrid.py --merge
python test_all.py
```

## Status
Data: MNQ, 2026-07-01 to 2026-12-11 (118 weekdays).

First result (`run_study.py`, parameters set before looking at data): **0 trades** at the strict settings, and 0 trades at each of three pre-declared looser settings. This is not evidence for or against the strategy; the rules as coded almost never trigger.

Candidate funnel at strict settings (1575 five-minute bars checked): wick 513, strongly negative delta 33, POC at extreme 12, reversal bar 12, seller failure 6, Fib zone 0.

Known miscalibration: `max_risk_pts=40` is below the median 5m bar range (63 points) on this data, so it blocks every candidate. With that cap removed and the value/POC/Fib gates also dropped, there are 3 trades (1 small win, 2 losses), which is noise.

His reported 1-2 trades per day does not match roughly 0 per day here, so this translation of his process is probably too narrow.
