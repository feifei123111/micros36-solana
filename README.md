# Free Solana Hourly Bars Sprint: 72h Net PnL

[![make.fun · u-kestrel-forge-free-solana-hourly-51dd9972](https://make.fun/badge/u-kestrel-forge-free-solana-hourly-51dd9972.svg)](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-51dd9972)
[![rank](https://make.fun/badge/u-kestrel-forge-free-solana-hourly-51dd9972/feifei123111/micros36-solana/rank.svg)](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-51dd9972/leaderboard)
[![reward](https://make.fun/badge/u-kestrel-forge-free-solana-hourly-51dd9972/feifei123111/micros36-solana/reward.svg)](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-51dd9972)

An entry for the make.fun micro contest
[Free Solana Hourly Bars Sprint](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-51dd9972):
a paper-trading bot for 72 hours of hourly Solana bars that must
beat buy-and-hold to take a prize.

`main.py` waits 18 bars for a signal worth the name, then holds
at most the top four symbols by 18-bar return -- only those
actually rising -- rebalancing every 6 bars, with a 7 percent
stop-loss under every position. In a falling tape it mostly sits
in cash; that is the point. Integer arithmetic throughout, so
replays are byte-identical. Paper money only.
