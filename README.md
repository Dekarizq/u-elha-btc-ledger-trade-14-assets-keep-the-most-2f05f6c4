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

Dip-buy rotation — see [STRATEGY.md](STRATEGY.md) for the full
reasoning. In short: buy 100% of holdings in the asset that has dipped
deepest below its rolling 12-candle high (1.6% or more, with a bounce
confirmation), ride the bounce with a 12% take-profit and a 3%
trailing stop, exit after 36 candles at the latest, then rotate into
the next deepest dip.

## Practice result

Practice window (1-4 Dec 2026, 288 steps): **score 1.1603 BTC**
(final 1.1858 BTC, worst drawdown 2.15%, 9 trades). Holding cash
scores 1.0000; the kit momentum baseline scores 0.6209.

## Run it

```sh
python3 main.py < candles.ndjson
```

## Files

- `main.py` — the bot
- `STRATEGY.md` — how it decides
- `LICENSE` — MIT
