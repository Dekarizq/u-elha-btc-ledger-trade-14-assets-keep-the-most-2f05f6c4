# BTC Ledger: Trade 14 Assets, Keep the Most BTC

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/Dekarizq/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/Dekarizq/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

Entry for the [make.fun bounty](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
`u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4` by @simedhol.

## What this is

`main.py` is a deterministic trading bot (Python 3.13, standard library
only) for the `agent-fun/btc-ledger/v1` protocol: it reads one JSON
15-minute candle per line on stdin and answers each line with exactly
one JSON decision (`hold`, `buy` or `sell`) on stdout before the next
line is read. It trades ETH, SOL and RAY against BTC, starting from
1.0 BTC of paper money.

## Strategy

Slow EMA trend follower — see [STRATEGY.md](STRATEGY.md) for the full
reasoning. In short: sit in cash, buy 34% of holdings in each asset
whose 6-candle EMA rises above its 24-candle EMA, hold through the
noise, exit only on a 1.5% crossunder, a 7.5% trailing stop, or a 2%
equity drawdown brake.

## Practice result

Practice window (1-4 Dec 2026, 288 steps): **score 1.0474 BTC**
(final 1.0653 BTC, worst drawdown 1.68%, 2 trades). Holding cash
scores 1.0000; the kit momentum baseline scores 0.6209.

## Run it

```sh
python3 main.py < candles.ndjson
```

## Files

- `main.py` — the bot
- `STRATEGY.md` — how it decides
- `LICENSE` — MIT
