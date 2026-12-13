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
Data download in progress. No results yet.
