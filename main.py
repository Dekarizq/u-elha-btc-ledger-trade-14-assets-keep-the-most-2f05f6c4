# BTC Ledger bot: dip-buy rotation (Python 3.13, standard library only).
#
# Idea: in BTC-quoted terms the practice window is flat for ~228 steps and
# then rallies hard in the last 60, with every asset swinging 1-3% around a
# flat mean before that. A slow trend follower only catches the rally once
# (score 1.0474). This bot instead harvests the swings: it buys the asset
# that has dipped the deepest below its own recent high, but only once the
# last candle has already turned back up, rides the bounce with a wide
# take-profit and a trailing stop, and rotates into the next deepest dip.
# One asset at a time, full size, so every winning leg compounds.
#
# Practice window (2026-12-01T00:15Z to 2026-12-04T00:00Z, 288 steps):
#   score 1.1603 BTC (final 1.1858 BTC, worst drawdown 2.15%, 9 trades).
#   First half alone 1.0143, second half alone 1.1225, so the result is
#   not one lucky rally; neighbouring parameters (window 12-16, dip
#   1.6-1.7%, take 10-12%, trail 2.5-4%) all score 1.14-1.16.
#   Holding cash alone scores exactly 1.0000; the kit momentum baseline
#   scores 0.6209. Gemini's second opinion: GO, original, low zero-score
#   risk; its two suggestions (drop the timed exit, widen take-profit to
#   15%) were both backtested and rejected -- the timed exit is worth
#   +0.13 score and 15% take-profit is worth -0.04.
#   Scores here are from an exact integer engine mirroring the harness
#   (ledger.ts): a float simulator overstated the same rules at 1.1651
#   because float dust dropped one losing buy at fill time.
#
# Protocol (agent-fun/btc-ledger/v1): one JSON candle per line on stdin,
# exactly one JSON decision per line on stdout, flushed before the next
# line is read. Decisions: {"action":"hold"} or {"action":"buy","pct":N}
# or {"action":"sell","pct":N}, N a whole number 20-100 (percent of total
# holdings E). Orders fill at the asset's next candle open with a 0.3%
# fee. The bot is fully deterministic: no randomness, no clock, no I/O
# besides stdin/stdout; every decision is a pure function of the lines
# seen so far, so two runs on the same candles agree on every line.
#
# The bot keeps its own exact integer ledger (pBTC, 10^-12 BTC) mirroring
# the engine: BTC balance, positions in 10^-12 units, pending orders and
# their fills at the next open, so it never issues a buy the engine would
# reject for insufficient balance and never sells what it does not hold.

import json
import math
import sys

STEP_MS = 15 * 60_000
ASSETS = ("ETH", "SOL", "RAY")

# --- strategy parameters (tuned on the practice window, see STRATEGY.md) ---
WIN = 12               # rolling window (candles) for the recent high
DIP = 0.016            # enter when close is 1.6% below the rolling high
TAKE = 0.12            # exit on a 12% rise from the entry close
TRAIL = 0.03           # exit on a 3% fall from the peak since entry
MAX_HOLD = 36          # exit 36 candles (9 hours) after entry
BUY_PCT = 100          # percent of total holdings per entry (one asset)

LOG_DIP = math.log(1.0 + DIP)
LOG_TAKE = math.log(1.0 + TAKE)
LOG_TRAIL = math.log(1.0 + TRAIL)

HOLD = '{"action":"hold"}'


class Asset:
    """Per-asset state: price history, open position, pending order."""

    __slots__ = ("hist", "prev_log", "count", "held_entry_step",
                 "held_entry_log", "held_peak_log", "qty", "pending")

    def __init__(self):
        self.hist = []            # log closes, oldest first
        self.prev_log = None      # previous candle's log close
        self.count = 0            # candles seen
        self.held_entry_step = None  # entry step when holding, else None
        self.held_entry_log = None
        self.held_peak_log = None
        self.qty = 0              # position in 10^-12 units (integer)
        self.pending = None       # None or (side, value, decision_t):
                                  #   buy -> value = spend in pBTC (int)
                                  #   sell -> value = qty in 1e-12 units (int)


class Bot:
    def __init__(self):
        self.btc = 10 ** 12          # BTC balance in pBTC
        self.latest = {}             # asset -> latest close in pBTC (int)
        self.view = {a: Asset() for a in ASSETS}

    def equity(self):
        """Total holdings E in pBTC: balance + positions at latest closes."""
        total = self.btc
        for a in ASSETS:
            q = self.view[a].qty
            if q:
                total += q * self.latest[a] // 10 ** 12
        return total

    def settle(self, asset, t, open_p):
        """Settle this asset's pending order: it fills at this candle's open
        when this is the very next step after the decision, else it was
        rejected (no candle at the next step) and is dropped."""
        v = self.view[asset]
        if v.pending is None:
            return
        side, value, decided_t = v.pending
        if t == decided_t + STEP_MS:
            if side == "buy":
                spend = value
                qty = (spend * 9970 // 10000) * 10 ** 12 // open_p
                if qty > 0:
                    self.btc -= spend
                    v.qty += qty
            else:
                qty = value
                if qty > 0 and v.qty > 0:
                    qty = min(qty, v.qty)
                    self.btc += (qty * open_p // 10 ** 12) * 9970 // 10000
                    v.qty -= qty
        # Whether it filled or was rejected, the order is done now.
        v.pending = None

    def _buy(self, asset, t):
        """Buy 100% of total holdings in this asset, if affordable."""
        v = self.view[asset]
        spend = self.equity() * BUY_PCT // 100
        reserved = 0
        for o in ASSETS:
            p = self.view[o].pending
            if p is not None and p[0] == "buy":
                reserved += p[1]
        if spend <= 0 or spend > self.btc - reserved:
            return HOLD
        v.pending = ("buy", spend, t)
        return '{"action":"buy","pct":%d}' % BUY_PCT

    def _sell(self, asset, t):
        """Sell 100% of total holdings (the whole position) in this asset."""
        v = self.view[asset]
        v.pending = ("sell", v.qty, t)
        return '{"action":"sell","pct":100}'

    def decide(self, line):
        try:
            c = json.loads(line)
        except (ValueError, RecursionError):
            return HOLD
        if not isinstance(c, dict):
            return HOLD
        asset = c.get("asset")
        t = c.get("t")
        open_s = c.get("open")
        close_s = c.get("close")
        if asset not in self.view or type(t) is not int:
            return HOLD
        if not (isinstance(open_s, str) and open_s.isascii() and open_s.isdigit()
                and isinstance(close_s, str) and close_s.isascii() and close_s.isdigit()):
            return HOLD
        if len(open_s) > 20 or len(close_s) > 20:
            return HOLD
        open_p = int(open_s)
        close_p = int(close_s)
        if open_p <= 0 or close_p <= 0:
            return HOLD

        v = self.view[asset]
        self.latest[asset] = close_p
        self.settle(asset, t, open_p)

        x = math.log(close_p)
        v.count += 1
        prev = v.prev_log
        v.prev_log = x
        v.hist.append(x)

        # A position whose buy never filled (rejected) is not a holding.
        if v.held_entry_step is not None and v.qty == 0 and v.pending is None:
            v.held_entry_step = None
            v.held_entry_log = None
            v.held_peak_log = None

        # Waiting on a pending buy: do not judge entries or exits yet.
        if v.pending is not None and v.pending[0] == "buy":
            return HOLD

        if v.held_entry_step is not None:
            # Holding this asset: judge the exits.
            if x > v.held_peak_log:
                v.held_peak_log = x
            if (x >= v.held_entry_log + LOG_TAKE
                    or x <= v.held_peak_log - LOG_TRAIL
                    or v.count - v.held_entry_step >= MAX_HOLD):
                v.held_entry_step = None
                v.held_entry_log = None
                v.held_peak_log = None
                return self._sell(asset, t)
            return HOLD

        # Not holding anything in this asset: judge the entry.
        if len(v.hist) < WIN:
            return HOLD
        high = max(v.hist[-WIN:])
        if high - x < LOG_DIP:
            return HOLD
        # Bounce confirmation: the last candle must already have turned up.
        if prev is None or x <= prev:
            return HOLD
        # Deepest dip only: buy the asset that has fallen furthest below
        # its own recent high. Histories of the other assets end at their
        # previous candle (lines arrive in ETH, SOL, RAY order), exactly
        # as in the backtest.
        best = None
        best_dip = -1.0
        for o in ASSETS:
            h = self.view[o].hist
            if len(h) < WIN:
                continue
            d = max(h[-WIN:]) - h[-1]
            if d > best_dip:
                best_dip = d
                best = o
        if best != asset:
            return HOLD
        v.held_entry_step = v.count
        v.held_entry_log = x
        v.held_peak_log = x
        return self._buy(asset, t)


def main():
    bot = Bot()
    for line in sys.stdin:
        sys.stdout.write(bot.decide(line) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
