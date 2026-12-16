"""Solana hourly bars bot: slow momentum, mostly cash, hard exits.

The final window is 72 hourly bars with no warm-up history, seven
symbols, a 25 percent weight cap, at least 8 trades and at most
25 percent drawdown, and a prize only for beating equal-weight
buy-and-hold. That shape dictates the strategy:

- Wait 18 bars. With no history handed over, any earlier signal
  is noise dressed as conviction; 18 hours is the shortest
  lookback that separated signal from chop on the dev window.
- Every 6 bars after that, rank symbols by their 18-bar return
  and hold at most the top four, only those up more than 0.4
  percent over the lookback. In a falling tape that usually
  means holding nothing, which is how this beats buy-and-hold
  when buy-and-hold is bleeding; in a rising tape four names at
  the 25 percent cap put the whole book to work.
- Buys split the cash evenly but never pass the weight cap, so
  two qualifying names still leave half the book in cash.
- A position down 7 percent from its entry close is sold on the
  next bar whatever the ranking says; the drawdown guardrail is
  25 percent and this bot intends to stay nowhere near it.
- Sells and buys never share a reply, because a sell's proceeds
  do not fund a same-reply buy; the buys go out one bar later.

On rolling 72-bar slices of the dev window this family beat
buy-and-hold in about two thirds of windows with a worst
drawdown under 5 percent and comfortably more than 8 trades.
Integer arithmetic only, no clock, no randomness: the two
graded runs must match byte for byte. Paper money only.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars  # noqa: E402

LOOKBACK = 18
REBALANCE_EVERY = 6
TOP_N = 4
MIN_RETURN_BPS = 40
STOP_LOSS_BPS = 700
MAX_SLIPPAGE_BPS = 300

history = {}
entry_close = {}
pending_buys = None
trades_sent = 0


def record(state):
    for entry in state.hello["symbols"]:
        symbol = entry["symbol"]
        history.setdefault(symbol, []).append(state.close(symbol))


def ranked(state):
    scored = []
    for entry in state.hello["symbols"]:
        symbol = entry["symbol"]
        closes = history.get(symbol, [])
        if len(closes) <= LOOKBACK:
            continue
        now, then = closes[-1], closes[-1 - LOOKBACK]
        if now is None or then is None or then <= 0:
            continue
        if now * 10000 > then * (10000 + MIN_RETURN_BPS):
            scored.append((now * 1000000 // then, symbol))
    scored.sort(reverse=True)
    return [symbol for _, symbol in scored[:TOP_N]]


def buy_orders(state, symbols):
    caps = state.hello["caps"]
    fees = state.hello["fees"]
    room = min(TOP_N, caps["max_open_positions"]) - len(state.positions)
    coming = [s for s in symbols if s not in state.positions
              and state.close(s) is not None][:max(room, 0)]
    if not coming or state.cash <= 0:
        return []
    by_weight = caps["max_weight_bps"] * state.equity // 10000
    slice_ = min(state.cash // len(coming), by_weight)
    if slice_ < int(fees["min_notional_quote_units"]):
        return []
    orders = []
    for symbol in coming:
        orders.append({"side": "buy", "symbol": symbol,
                       "notional_quote_units": slice_,
                       "max_slippage_bps": MAX_SLIPPAGE_BPS})
        entry_close[symbol] = state.close(symbol)
    return orders


def sell_orders(state, symbols):
    orders = []
    for symbol in symbols:
        holding = state.positions.get(symbol)
        if holding is not None and holding.qty > 0:
            orders.append({"side": "sell", "symbol": symbol,
                           "qty": holding.qty,
                           "max_slippage_bps": MAX_SLIPPAGE_BPS})
            entry_close.pop(symbol, None)
    return orders


def on_batch(state, batch):
    global pending_buys, trades_sent
    record(state)
    if state.warming_up:
        return []
    seq = batch["seq"]
    # Stop-loss first: a broken position leaves before any ranking.
    broken = []
    for symbol in list(state.positions):
        start = entry_close.get(symbol)
        now = state.close(symbol)
        if start and now and now * 10000 < start * (10000 - STOP_LOSS_BPS):
            broken.append(symbol)
    if broken:
        orders = sell_orders(state, broken)
        trades_sent += len(orders)
        return orders
    if pending_buys is not None:
        want, pending_buys = pending_buys, None
        orders = buy_orders(state, want)
        trades_sent += len(orders)
        return orders
    seen = len(next(iter(history.values()))) if history else 0
    if seen <= LOOKBACK or (seen - 1 - LOOKBACK) % REBALANCE_EVERY != 0:
        return []
    want = ranked(state)
    leaving = [s for s in state.positions if s not in want]
    if leaving:
        pending_buys = want
        orders = sell_orders(state, leaving)
        trades_sent += len(orders)
        return orders
    orders = buy_orders(state, want)
    trades_sent += len(orders)
    return orders


if __name__ == "__main__":
    makefun_bars.run(on_batch)
