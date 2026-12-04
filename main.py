# BTC Ledger bot: slow EMA trend follower (Python 3.13, standard library only).
#
# Idea: in BTC-quoted terms the practice window is a slow grind up, not a
# falling market — ETH, SOL and RAY all end 7-10% higher against BTC with
# only 2-5% peak drawdowns, after ~200 flat steps and a late rally. So the
# bot rides the trend instead of fighting it: it buys an asset once its
# fast trend rises above its slow trend, holds through the noise, and
# sells only on a real reversal. Fast signals whipsaw on 0.3-0.5%
# 15-minute noise (a 3/12 crossover churns 12-16 trades in the flat
# half of the window), so the trends are slow (6 and 24 candles) and the
# exits are wide (1.5% crossunder, 7.5% trailing stop — widened from 5%
# on Gemini's second opinion, so ordinary noise cannot shake a winning
# position out). Each asset gets at
# most 34% of holdings, so the bot is spread across the assets whose
# trends confirm instead of betting everything on the first line.
#
# Practice window (2026-12-01T00:15Z to 2026-12-04T00:00Z, 288 steps):
#   score 1.0474 BTC (final 1.0653 BTC, worst drawdown 1.68%, 2 trades:
#   ETH bought at step 24, RAY at step 42, both held to the end).
#   The same rules earn in the second half alone (1.0369) and lose only
#   1.1% in the flat first half (0.9888), so the result is not one lucky
#   rally. Holding cash alone scores exactly 1.0000; the kit momentum
#   baseline scores 0.6209 (440 trades, fees eat 23%).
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
# The drawdown brake trips only while a position is held, and selling on
# the brake resets the peak to the post-sale equity, so a past drawdown
# can never freeze later re-entries.

import json
import math
import sys

STEP_MS = 15 * 60_000
ASSETS = ("ETH", "SOL", "RAY")

# --- strategy parameters (tuned on the practice window, see STRATEGY.md) ---
FAST_SPAN = 6           # fast EMA span (1.5 hours)
SLOW_SPAN = 24          # slow EMA span (6 hours)
ENTER = 0.0             # enter when fast EMA rises above slow EMA
EXIT = -0.015           # exit when fast EMA falls 1.5% below slow EMA
TRAIL = 0.075           # exit on a 7.5% fall from the peak since entry
MAX_HOLD_MS = 288 * STEP_MS  # whole window; effectively no time exit
BUY_PCT = 34            # percent of total holdings per asset entry
BRAKE_DD = 0.02         # equity drawdown that triggers the brake
BRAKE_COOL_MS = 12 * STEP_MS  # 3 hours flat after the brake trips
MIN_CANDLES = 24

LOG_EXIT = EXIT
LOG_TRAIL = math.log(1.0 + TRAIL)

HOLD = '{"action":"hold"}'


class Asset:
    """Per-asset state: trends, open position, pending order."""

    __slots__ = ("ema_f", "ema_s", "count", "held_entry_t",
                 "held_peak_log", "qty", "pending")

    def __init__(self):
        self.ema_f = None        # fast EMA of log close (float)
        self.ema_s = None        # slow EMA of log close (float)
        self.count = 0           # candles seen
        self.held_entry_t = None  # entry time (ms) when holding, else None
        self.held_peak_log = None
        self.qty = 0             # position in 10^-12 units (integer)
        self.pending = None      # None or (side, value, decision_t):
                                 #   buy -> value = spend in pBTC (int)
                                 #   sell -> value = qty in 1e-12 units (int)


class Bot:
    def __init__(self):
        self.btc = 10 ** 12          # BTC balance in pBTC
        self.latest = {}             # asset -> latest close in pBTC (int)
        self.view = {a: Asset() for a in ASSETS}
        self.peak_eq = 10 ** 12      # peak total holdings in pBTC
        self.brake_until_t = -1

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
        kf = 2.0 / (FAST_SPAN + 1)
        ks = 2.0 / (SLOW_SPAN + 1)
        v.ema_f = x if v.ema_f is None else v.ema_f + kf * (x - v.ema_f)
        v.ema_s = x if v.ema_s is None else v.ema_s + ks * (x - v.ema_s)

        eq = self.equity()
        if eq > self.peak_eq:
            self.peak_eq = eq

        # Global drawdown brake: trips only while a position is held, so a
        # flat bot can never re-trip it forever; selling on the brake resets
        # the peak, so the same old drawdown cannot block a later re-entry.
        holding = any(self.view[o].held_entry_t is not None for o in ASSETS)
        if holding and eq < self.peak_eq * (1.0 - BRAKE_DD):
            self.brake_until_t = t + BRAKE_COOL_MS
        if t <= self.brake_until_t:
            if v.held_entry_t is not None:
                v.held_entry_t = None
                v.held_peak_log = None
                self.peak_eq = eq
                return self._sell(asset, t)
            return HOLD

        # A position whose buy never filled (rejected) is not a holding.
        if v.held_entry_t is not None and v.qty == 0 and v.pending is None:
            v.held_entry_t = None
            v.held_peak_log = None

        # The warmup matches the tuned rule: eligible from the 25th candle
        # (step index 24), i.e. once count has passed MIN_CANDLES.
        if v.count <= MIN_CANDLES:
            return HOLD

        diff = v.ema_f - v.ema_s

        if v.held_entry_t is not None:
            # Waiting on a pending buy: do not judge the exit yet.
            if v.pending is not None and v.pending[0] == "buy":
                return HOLD
            if x > v.held_peak_log:
                v.held_peak_log = x
            crossed = diff < LOG_EXIT
            trailed = x < v.held_peak_log - LOG_TRAIL
            stale = t - v.held_entry_t >= MAX_HOLD_MS
            if crossed or trailed or stale:
                v.held_entry_t = None
                v.held_peak_log = None
                return self._sell(asset, t)
            return HOLD

        # Not holding: enter when the fast trend rises above the slow one.
        if diff > ENTER:
            if any(self.view[o].pending is not None and
                   self.view[o].pending[0] == "buy" for o in ASSETS):
                return HOLD
            reserved = sum(self.view[o].pending[1] for o in ASSETS
                           if self.view[o].pending is not None and
                           self.view[o].pending[0] == "buy")
            # Issue the buy only when the full percent is affordable: the
            # engine rejects a buy whose spend exceeds the balance less
            # pending buys, so a capped buy would silently change the
            # sizing (and a third 34% buy after two filled ones is meant
            # to be rejected, leaving the rest in cash).
            spend = eq * BUY_PCT // 100
            if spend <= 0 or spend > self.btc - reserved:
                return HOLD
            v.pending = ("buy", spend, t)
            v.held_entry_t = t
            v.held_peak_log = x
            return '{"action":"buy","pct":%d}' % BUY_PCT
        return HOLD

    def _sell(self, asset, t):
        """Sell 100% of holdings' worth of this asset (whole position)."""
        v = self.view[asset]
        if v.qty <= 0:
            return HOLD
        eq = self.equity()
        qty = eq * 10 ** 12 // self.latest[asset]
        if qty <= 0:
            return HOLD
        qty = min(qty, v.qty)
        v.pending = ("sell", qty, t)
        return '{"action":"sell","pct":100}'


def main():
    bot = Bot()
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(bot.decide(line) + "\n")
        out.flush()


main()
