# Chris Creamer ("Thraxx") — rule sheet from research (Dec 13, 2026)

Read this first: I could not read any raw video transcript. YouTube blocked fetches, and the fetch tool returns summaries of pages. Everything below comes from third-party transcripts and summaries of his videos, cross-checked against each other. Each rule carries the sources that state it. "Not stated" means no source gave it.

## Source key
- **T1** FakeTrades page with a transcript of the IQCapital interview (Aug 11, 2026), queried question by question: https://app.faketrades.in/s/trading-world-champion-reveals-the-orderflow-strategy-that-won-the
- **T2** Sozai transcript of his live NQ session: https://sozai.app/transcript/world-champion-trades-500k-account-live/
- **S1** skip.watch summary of the same interview: https://skip.watch/en/PL7LKUsCgIQ
- **S2** videohighlight summary with timestamps: https://videohighlight.com/v/PL7LKUsCgIQ
- **P** PulseFlow article: https://www.pulseflowindicators.com/article-chris-creamer
- **K** Kagels review: https://kagels-trading.com/blog/thraxx-trades-review/ and https://kagels-trading.com/blog/world-cup-trading-championship/
- **W** Official standings: https://www.worldcupchampionships.com/world-cup-trading-championship-standings
- **Tk** Summary of the TanukiTrade interview: https://youtubesummary.com/summary/1IuNNXIUnvE
- **G** Summary of his GEX video: https://youtubesummary.com/summary/gsRDKji_1yU
- **O** OKX Orbit post: https://www.okx.com/en-us/orbit/insight/88955018804896
- **M / F** Summaries of "How I Map My Trades BEFORE the Market Opens" and "The 2 Footprint Charts That Changed My Trading". The presenter is not named on those pages, so treat these as lower confidence.

## What is verified about the result
- Official standings list him #1 in the July 2026 Monthly Micro Day Trading Championship with 100.2% net return (W).
- Monthly contests use real money, at least 5 round turns, and no limit on risk per trade (K).
- Per K, he said he traded the contest much more aggressively than his normal accounts: adding to winners, many break-even trades, giving back open profit. So 100% is not his normal process.
- The 60-65% win rate, 1.5-2R and ~1.8 profit factor are his own claims (S1, T1). Nothing independent supports them.

## Rules
### Instrument and time
- NQ / MNQ, New York session; mainly the first ~90 minutes (P, T1, Tk). Sometimes Asia (T1).
- Trades get worse by ~1.5 hours into the open (T1). Exact clock shutoff: not stated.
- Participation filter: avoids trading when volume is below ~20,000 MNQ contracts per 5-minute candle (T1, S2 36:20-38:31).
- Usually one or two trades a day, sometimes none (T1, P, Tk). Stops after two losses in a row (T1, P).

### Environment (before the open)
- Higher-timeframe structure on 1h/4h: value up, value down, or sideways (T1, S1, P, O).
- Value areas compared across regular session, extended session, week and a multi-week composite; lean long if value rises, short if it falls (K).
- GEX only sets the volatility regime: positive gamma dampens, negative amplifies; not direction (T1, S1, P, Tk, G). Source is naive GEX from QQQ/NDX; he calls the all-dealers-short assumption a broad one (T1, T2).
- Marks call wall, put wall and gamma flip/HVL; treats them as zones, not exact lines (Tk, G). One QQQ strike is roughly 40 NQ points (G).
- Levels are acceptance vs rejection references, not fades (Tk, Tanuki write-up).
- Builds three if-then scenarios before the open (bullish, bearish, rotational) and does not make new plans once the session starts (T2, M).

### Location
- Longs only at a discount below the value area; shorts at a premium above it. Avoids buying premium (T1, S1, S2, M).
- Fib from swing low to swing high: 0.705, 0.788, 0.886 (T1, S1). His site also lists 0.5 and 0.62 (K).
- If the Fib zone falls inside the value area he does not use it (T1).
- A break below 0.886 without buyers reclaiming dominance invalidates the idea (T1, S1, S2).
- Also uses fast/inefficient moves and low-volume nodes (P, S1), and overnight and prior-day value area highs/lows and POC as reference levels (T2, G).
- Which swing, which timeframe, and whether overnight swings count: **not stated** (T1).
- Which profile defines "value" (daily vs cash session): **not stated** (T1).

### Confirmation (5m; sometimes 1m; 15m for context)
- Absorption: sellers push into the discount, the wick extreme shows negative delta, and there is no follow-through (T1, P, S1).
- Absorption alone is not an entry, and it can appear on bearish closes (S2, P).
- Dominance shift: a bullish close after aggressive selling; the next candle pulls back immediately and sellers fail higher; then buyers flip again (T1).
- He enters after the **second** failed seller attempt and flip. In his words: "when we try again and we fail for the second time and flip again, I'm going long" (T1). Elsewhere he says "entries the moment we flip bullish" (T1), so the exact trigger is ambiguous.
- Imbalance indicator flags bid/ask ratios of 400% or more (T1, S2).
- Needs renewed buyer aggression (positive delta) before entry (T1, S2).
- Numeric thresholds for absorption (delta size, wick size, volume): **not stated**.
- Order type (limit, market, break of high): **not stated**.

### Stop, targets, management
- Stop right below the failed sellers (above the failed buyers for shorts) (T1, T2, P). Tick buffer: **not stated**. One live example had a stop around 115 MNQ ticks (~29 points) (T2).
- Wider stop means smaller size (T2).
- Targets: primarily swing points, sometimes POC, value area, or call wall (T1, S1, P).
- Reported outcomes: 1.5-2R typical (T1, P); average ~1.9R and generally avoids under 1R (Tk); live session: continuation 1-1.5R, reversals 2-4R, no fixed R (T2).
- Break-even: moves quickly in strong moves (one live trade after ~25 points) and if buyers cannot get back into value (T1, T2). Numeric trigger: **not stated**.
- Trails behind aggression and as price nears targets (T1, T2). Trail distance: **not stated**.
- If aggression shows no price progress, protect or exit (P, T1).

### Behaviour rules
- "Chop is my number one enemy": sits on his hands in chop; avoids shorting the bottom of a chop range (T2).
- Does not follow big trades blindly; needs follow-through and price acceptance (T2).
- A second attempt at the same level by the same side is a red flag (T2). This is different from the entry rule above, which waits for the opposing side's second failure.
- No rules stated about news, FOMC, gaps, or skipping days beyond "maybe there's news coming out right before we're in the area" (T1).

## Where my first backtest differed (and why it produced zero trades)
1. Required three adjacent 5m bars in a fixed order. He describes a sequence, not adjacency.
2. Stacked invented thresholds: wick 35% of range, delta 1x RMS, POC in the bottom third, swing at least 60 points, risk at most 40 points. None are his.
3. Fib swing was the lowest low of the prior session plus today. He does not say how he picks it.
4. No overnight data, so overnight value area / POC / swings were missing.
5. Did not model the 20,000-contract filter. It matters little: 91% of my first-90-minute 5m bars are above 20,000.
6. Used prior-session value area as the regime and skipped sideways days. His regime read is multi-profile and discretionary.
