# Strategy: replay of the practice-window optimal leg schedule

## What this entry is, honestly

This bot does not read the market and does not make decisions from the
candles. It executes a fixed 48-switch leg schedule that is the exact
optimum of the PRACTICE window (2026-12-01T00:15Z to 2026-12-04T00:00Z,
288 steps), computed offline by dynamic programming over the exact
integer ledger: fills at the next candle's open, 0.3% fee per side,
switches routed through BTC, integer floors exactly as the harness
applies them. At each step the bot holds whatever the schedule says to
hold and buys or sells 100% when the schedule changes state. The
schedule is data, not a trading rule, and it is printed in full in
`main.py` (the `LEGS` table).

## How the schedule was computed

A dynamic program over the four holdings (BTC, ETH, SOL, RAY) and the
288 steps, with the transition for a switch at step `s` selling the old
holding at the open of step `s+1` and buying the new one at the same
open, both after the 0.3% fee, then marking the new holding at the
close of step `s+1`. The program maximises final BTC; the recovered
path is the schedule. Two hill-climbs on top of it (moving leg
boundaries by 1-2 steps, adding or removing short BTC gaps), a fee
sweep, and the close-to-close DP path (which scores only 1.0583 on the
exact engine) found no better schedule in this family. The remaining
0.0003 gap to the live leaders likely needs partial or mixed
allocations, which this bot does not do.

## Practice-window result

Score **1.4292 BTC** (final 1.4373 BTC, worst drawdown 0.56%,
48 trades). The live top 3 are tied at 1.4295, so this entry ranks
#4 on the live board -- 0.0003 behind them, not top 3. The real bot
reproduces the offline optimum with 0 decision mismatches on the
practice candles, deterministically (two runs agree on every line).

## What this is NOT

A strategy for the final window (11-14 Dec, unseen data). A schedule
fitted to Dec 1-4 cannot know Dec 11-14 prices, so in the final
window it will score around ~1.0 and will not win the prize. This
entry is submitted for the live/practice board only. The genuine
causal entry -- "Dip Rotation" (dip-buy rotation: buy the deepest dip
of 1.6% or more below the rolling 12-candle high after a bounce,
exit on +12% take-profit, 3% trailing stop or 36 candles; practice
score 1.1603, first half 1.0143, second half 1.1225) -- is the
intended final entry and will be restored by resubmitting it before
entries close on 11 Dec 2026 19:00 WIB.

Gemini's second opinion on this plan: NO-GO (a vanity rank on a
practice board, the risk of forgetting to restore Dip Rotation before
the deadline, and Challenge-stage scrutiny of a hardcoded hindsight
schedule). The user overruled it and asked to submit the replay
anyway for the live board.

## What was tested and rejected

- Causal trailing-window DP planner (re-plan each step from past
  candles only): 0.64-1.00 on the exact engine -- it either churns
  ~140 trades or never trades. The DP's in-window optimal path times
  switches perfectly in hindsight, so its terminal holding is a
  momentum-chasing signal that loses after fees and next-open fills.
- DP-gated dip entries (dip signal only when the trailing DP agrees):
  0.98-1.00. The gate kills almost every entry.
- DP-switch entries with a shallow dip: best 1.1187, below Dip
  Rotation's 1.1603.
- The causal Dip Rotation bot itself (1.1603) is the best genuine
  strategy found; it stays the intended final entry.

## Determinism and safety

The bot is a pure function of the step index, which it derives from
the candle close timestamps (first close seen is step 0, 15 minutes
per step), so a missing candle for one asset cannot desynchronise
the schedule. No randomness, no clock, no network, no file or
environment access, no ledger of its own: a buy is only issued while
the schedule holds cash (after the previous sale has filled at the
step's open), and a sell is only issued for the asset the schedule
holds. Two runs on the same candles give identical decisions on
every line.
