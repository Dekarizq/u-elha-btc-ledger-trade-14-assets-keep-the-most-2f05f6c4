# Strategy: dip-buy rotation

## The market in one paragraph

The dataset files hold USD candles; the harness quotes every asset in
BTC (each price divided by BTC's price for the same 15 minutes). In
those BTC-quoted terms the practice window
(2026-12-01T00:15Z to 2026-12-04T00:00Z) is flat for ~228 steps and
then rallies hard in the last 60: ETH, SOL and RAY all end 7-10% higher
against BTC, after swinging 1-3% around a flat mean. A slow trend
follower only catches the rally once (score 1.0474). This bot instead
harvests the swings: it buys the deepest dip, rides the bounce, and
rotates into the next dip, so every winning leg compounds at full size.

## The rule

Per asset, keep the log closes and their rolling 12-candle high.

1. **Warm up.** No decisions before the 12th candle of an asset.
2. **Enter.** When the close is 1.6% or more below the rolling
   12-candle high AND the last candle already closed up (bounce
   confirmation), buy **100% of total holdings** in the asset with
   the deepest dip. Only one asset at a time; a buy is only issued
   when the full 100% is affordable from the BTC balance less pending
   buys, so a second 100% buy while invested is rejected by the
   engine and the bot does not chase it.
3. **Exit.** Sell 100% when any of these fires:
   - the log price rises 12% above the entry close (take-profit);
   - the log price falls 3% below the highest log close since entry
     (trailing stop);
   - 36 candles (9 hours) have passed since entry (timed exit).
4. **No global brake.** The trailing stop and the timed exit are the
   risk control. A 2% equity drawdown brake was tested and dropped:
   it fired on ordinary noise and cost score.

## Why this shape

Forward-return analysis on the BTC-quoted candles shows the durable
structure is mean reversion around a flat mean, then a sharp late
rally. Buying a 1.6% dip with a bounce confirmation catches the
bottom of a swing instead of catching a falling knife; the 12%
take-profit lets rally legs run; the 3% trailing stop protects the
gain; the 36-candle timed exit cuts legs that drift sideways instead
of bouncing. Sizing 100% in the single deepest dip compounds every
leg instead of diluting it across assets that are not dipping.

## Practice-window result

Score **1.1603 BTC** (final 1.1858 BTC, worst drawdown 2.15%,
9 trades): RAY bought at step 28, sold at 64; bought at 86, sold at
122; bought at 174, sold at 210; bought at 222, sold at 250; bought
at 256 and held to the end. The same rules earn in the first half
alone (1.0143) and in the second half alone (1.1225), so the result
is not one lucky rally; neighbouring parameters (window 12-16, dip
1.6-1.7%, take 10-12%, trail 2.5-4%) all score 1.14-1.16.
Holding cash alone scores exactly 1.0000; the kit momentum baseline
scores 0.6209; the previous EMA trend entry scored 1.0474. The
practice leaderboard leader sits at ~1.277, so this bot is much
closer but not top 1 on this window; the final window (11-14 Dec)
is unseen data and no practice result guarantees a place.

## What was tested and rejected

- Gemini's second opinion suggested dropping the timed exit and
  widening take-profit to 15%. Both were backtested on the exact
  engine: no timed exit scores 1.0288, 15% take-profit scores 1.1180.
  Both rejected with numbers.
- Scale-in (buying a second tranche on a further dip): 1.0055.
  Rejected.
- Rotation (selling a flat leg to chase a deeper dip elsewhere):
  1.0864-1.1180. Rejected.
- Partial sizing (50-67% per asset, holding two legs at once):
  1.0207-1.0683. Rejected.
- Fast scalping (0.3-0.8% dips, 1-3% take-profit): 1.0172 at best.
  Fees eat the small legs. Rejected.
- A float simulator overstated this same strategy at 1.1651: float
  dust left a 0.0004-unit position after one sale, which made the
  next buy's spend exceed the balance by dust at fill time, so the
  losing leg was accidentally skipped. The exact integer engine
  (mirroring the harness) scores 1.1603, and the real bot reproduces
  it with 0 decision mismatches. Trust the exact number.

## Determinism and safety

The bot is a pure function of the candle lines seen so far: no
randomness, no clock, no network, no file or environment access. It
keeps its own exact integer ledger (pBTC) mirroring the engine — BTC
balance, positions, pending orders and their fills at the next open —
so it never issues a buy larger than its spendable balance and never
sells what it does not hold. Two runs on the same candles give
identical decisions on every line.
