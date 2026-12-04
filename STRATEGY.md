# Strategy: slow EMA trend follower

## The market in one paragraph

The dataset files hold USD candles; the harness quotes every asset in
BTC (each price divided by BTC's price for the same 15 minutes). In
those BTC-quoted terms the practice window
(2026-12-01T00:15Z to 2026-12-04T00:00Z) is a slow grind up, not a
falling market: ETH, SOL and RAY all end 7-10% higher against BTC
with only 2-5% peak drawdowns, after ~200 flat steps and a late rally.
So the bot rides the trend instead of fighting it. Fast signals
whipsaw on 0.3-0.5% 15-minute noise — a 3/12-candle crossover churns
12-16 trades in the flat half of the window — so the trends are slow
and the exits are wide.

## The rule

Per asset, keep a fast EMA (6 candles, 1.5 hours) and a slow EMA
(24 candles, 6 hours) of the log close.

1. **Warm up.** No decisions before the 25th candle of an asset.
2. **Enter.** When the fast EMA rises above the slow EMA, buy
   **34% of total holdings** in that asset. Each asset is judged on
   its own trend, so the bot spreads across the assets whose trends
   confirm instead of betting everything on the first line. A buy is
   only issued when the full 34% is affordable from the BTC balance
   less pending buys — a third 34% buy after two filled ones is
   rejected by the engine, leaving the rest in cash, and the bot does
   not chase it.
3. **Exit.** Sell 100% when any of these fires:
   - the fast EMA falls 1.5% below the slow EMA (a real reversal,
     not noise);
   - the log price falls 7.5% below the highest log close since entry
     (trailing stop — widened from 5% on Gemini's second opinion, so
     ordinary noise cannot shake a winning position out);
   - 288 candles have passed since entry (effectively never).
4. **Drawdown brake.** If total holdings fall 2% below their peak
   *while a position is held*, sell everything and stay flat for 12
   candles (3 hours). The brake trips only while invested, and
   selling on it resets the peak to the post-sale equity, so a past
   drawdown can never freeze later re-entries — a trap found while
   testing, where a latched brake blocked the whole late rally.

## Why this shape

Forward-return analysis on the BTC-quoted candles shows no edge in
dip-buying or in fast momentum; the only durable structure is the
slow trend itself. The entries are deliberately late (24-candle
warmup, 6/24 EMAs) because the cost of entering a few hours late in
a 3-day trend is small, while the cost of churning in flat noise is
0.3% per trade plus the whipsaw losses. The exits are deliberately
wide for the same reason. Sizing 34% per asset caps the damage any
single asset can do and leaves cash in reserve.

## Practice-window result

Score **1.0474 BTC** (final 1.0653 BTC, worst drawdown 1.68%,
2 trades): ETH bought at step 24, RAY at step 42, both held to the
end. The same rules earn in the second half alone (1.0369) and lose
only 1.1% in the flat first half (0.9888), so the result is not one
lucky rally; neighbouring parameters (EMA 6-12 / 24-48, exit
-1% to -1.5%) all score above 1.03. Holding cash alone scores
exactly 1.0000; the kit momentum baseline scores 0.6209 (440
trades, fees eat 23%). The practice leaderboard leader sits at
~1.052, so this bot is competitive there; the final window
(11-14 Dec) is unseen data and no practice result guarantees a
place.

## Determinism and safety

The bot is a pure function of the candle lines seen so far: no
randomness, no clock, no network, no file or environment access. It
keeps its own exact integer ledger (pBTC) mirroring the engine — BTC
balance, positions, pending orders and their fills at the next open —
so it never issues a buy larger than its spendable balance and never
sells what it does not hold. Two runs on the same candles give
identical decisions on every line.
