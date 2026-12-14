# What Creamer says he does - from his own videos (auto-transcripts read in the built-in browser, Dec 14 2026)
Sources: [A] "How Absorption Actually Works on a Footprint Chart" (bXNlCwsit80); [B] "Complete Orderflow Trading Course (AR Model)" (PkzTQ2_0vpw), chapters 5-8,10,12-13. More videos listed in his channel (stacked imbalances 2Ol9UzGh5mQ, continuation models raCTiS4RNno, pre-market map zT5jcvUM6iU, etc.) not yet read.

## His process (his words, condensed)
1. Location first. Absorption "in the middle of chop usually means nothing". Location = prior high/low, liquidity sweep, HTF level, session extreme, GAMMA level. [A]
2. Premium/discount = location filter, not a signal. Range = significant 5m/15m swing low to swing high; value area from volume profile; above value = premium, below = discount. Longs in discount, shorts in premium. [B ch6]
3. Fib on the range: 0.5, 0.62, 0.705, 0.788, 0.886, 1.1. Focus zone 0.705-0.886. If price CLOSES beyond 0.886 (on the 5m/15m/1h he watches) the zone is invalid. Fibs drawn one-sided, in the direction of his bias. HTF (daily/4h/1h) must agree. A DarkPool Decoder indicator narrows the zone to three levels. [B ch6]
4. Absorption = high effort, little result at a meaningful location. Look at volume, delta, imbalances, and where the PC (POC) sits in the candle/body. Repeated failed attempts, wicks, next candle fails to continue. Absorption is evidence, NOT the signal. [A]
5. Confirmation: delta/pressure flips, continuation fails, breakout fails to gain acceptance. If no flip, wait. [A]
6. Stop: on the other side of where the absorption occurred (above the highs for a short). Examples in live sessions: ~25 pt risk. [A][B ch12-13]
7. Management: move to breakeven after ~25 pts of profit; then trail behind the 5m candle / PC of last 15m candle. Positive-gamma (compression) day: take profit quicker, expect snap-backs. Negative-gamma (expansion) day: hold and trail. [B ch8,12,13]
8. Targets: GEX levels (call wall, put wall, HVL, "P1"), LVNs, Asia-range extension levels (AVR+). [B ch7,8,12,13]
9. Live sessions show ~2-3 trades, ~50 pts typical winners, BE exits, stops after chop; "ATR large -> small size"; "green on the day, call it". [B ch12-13]

## Testability with data on hand
| piece | testable? |
| Fib 0.705-0.886 zone, close-beyond-0.886 invalidation | yes (done in backtest2) |
| Premium/discount vs value area | yes (prior RTH / overnight VA) |
| Absorption (bar delta, POC position, wick, failed continuation) + delta flip | approximated at 5m-bar level |
| Cell-level footprint imbalances (400%+), stacked imbalances, big trades | NO - only bar-level delta/POC kept; ticks were reduced to save credit |
| GEX levels (call wall, put wall, HVL), gamma regime | NO - no free historical options open interest (OCC: paid; Tanuki: no history) |
| HTF bias (daily/4h/1h) | partly (value migration proxy) |
| DarkPool Decoder zone | NO - proprietary indicator |
| Asia-range extension (AVR+) | partly (overnight bars available; his exact calc unknown) |
| Discretion: "significant" swings, skipping chop, size by ATR | NO - not mechanizable without inventing thresholds |

## Stacked imbalances (Creamer, video 2Ol9UzGh5mQ, his words)
- Imbalance = diagonal bid-vs-ask comparison (bid on one row vs ask on row above), 400% (4x) filter. Stacked = consecutive levels in one candle (examples 4-5 levels).
- Read only after the candle closes (mid-candle imbalances can disappear). Not a trade by itself: needs location + confirmation; shows aggression, not who wins.
- Uses: (1) confirm aggression; (2) revisit zone as support/resistance (not always); (3) gap quality: low-volume node + stacked imbalances = real fair value gap; (4) failed aggression (imbalances light up, no price progress, dominance flips) = absorption.
- Testability: needs per-price-level bid/ask volume (footprint cells). We stored only 5m bar totals, so NOT testable on current data. Needs tick data on those days; Databento credit spent, NinjaTrader replay dropped by user.
