"""DCA Tracker: a tiny CLI to log crypto buys and sells, and see average entry
price, realized PnL and unrealized PnL.

Coin names are CoinGecko IDs (e.g. bitcoin, ethereum, solana).
Prices come from the public CoinGecko API, no API key needed.
Cost basis uses the average-cost method.
"""
import argparse
import csv
import json
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

DATA_FILE = Path("trades.csv")
FIELDS = ["date", "coin", "side", "usd", "price"]
API_URL = "https://api.coingecko.com/api/v3/simple/price"
EPS = 1e-12


def load_trades(path=DATA_FILE):
    """Read all logged trades. Rows without a side column count as buys."""
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return [
            {
                "date": row["date"],
                "coin": row["coin"],
                "side": row.get("side") or "buy",
                "usd": float(row["usd"]),
                "price": float(row["price"]),
            }
            for row in csv.DictReader(f)
        ]


def add_trade(coin, usd, price, side="buy", path=DATA_FILE, day=None):
    """Append one trade to the CSV file (creates it with a header if needed)."""
    if side not in ("buy", "sell"):
        raise ValueError("side must be 'buy' or 'sell'")
    if usd <= 0 or price <= 0:
        raise ValueError("usd and price must be positive")
    path = Path(path)
    if side == "sell":
        position = summarize(load_trades(path)).get(coin.lower())
        if position is None or usd / price > position["qty"] + EPS:
            raise ValueError("cannot sell more than you hold")
    is_new = not path.exists()
    with path.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow(
            {
                "date": day or date.today().isoformat(),
                "coin": coin.lower(),
                "side": side,
                "usd": usd,
                "price": price,
            }
        )


def summarize(trades):
    """Replay trades in order and return, per coin: remaining cost basis
    (invested), quantity held, average buy price and realized PnL."""
    book = defaultdict(lambda: {"invested": 0.0, "qty": 0.0, "realized": 0.0})
    for t in trades:
        pos = book[t["coin"]]
        qty = t["usd"] / t["price"]
        if t["side"] == "buy":
            pos["invested"] += t["usd"]
            pos["qty"] += qty
        else:
            if qty > pos["qty"] + EPS:
                raise ValueError(f"sold more {t['coin']} than held")
            avg = pos["invested"] / pos["qty"]
            cost = qty * avg
            pos["realized"] += t["usd"] - cost
            pos["invested"] -= cost
            pos["qty"] -= qty
    result = {}
    for coin, pos in book.items():
        open_qty = pos["qty"] if pos["qty"] > EPS else 0.0
        result[coin] = {
            "invested": pos["invested"] if open_qty else 0.0,
            "qty": open_qty,
            "avg_price": pos["invested"] / open_qty if open_qty else None,
            "realized": pos["realized"],
        }
    return result


def fetch_prices(coins):
    """Get current USD prices for a list of CoinGecko IDs."""
    query = urlencode({"ids": ",".join(coins), "vs_currencies": "usd"})
    with urlopen(f"{API_URL}?{query}", timeout=10) as resp:
        data = json.load(resp)
    return {c: data[c]["usd"] for c in coins if c in data}


def pnl(position, current_price):
    """Return (current value, unrealized profit in USD, in %) for an open position."""
    value = position["qty"] * current_price
    profit = value - position["invested"]
    return value, profit, profit / position["invested"] * 100


def print_report(path=DATA_FILE):
    summary = summarize(load_trades(path))
    if not summary:
        print("No trades yet. Add one with: python dca_tracker.py buy bitcoin 100 95000")
        return
    open_coins = [c for c, p in summary.items() if p["qty"] > 0]
    prices = fetch_prices(open_coins) if open_coins else {}
    print(f"{'coin':<12}{'held':>12}{'avg price':>12}{'now':>12}{'unreal $':>10}{'real $':>10}")
    total_real = 0.0
    for coin, pos in sorted(summary.items()):
        total_real += pos["realized"]
        if pos["qty"] == 0:
            print(f"{coin:<12}{'closed':>12}{'-':>12}{'-':>12}{'-':>10}{pos['realized']:>10.2f}")
            continue
        now = prices.get(coin)
        if now is None:
            print(f"{coin:<12}{pos['qty']:>12.6f}{pos['avg_price']:>12.2f}{'n/a':>12}{'-':>10}{pos['realized']:>10.2f}")
            continue
        _, profit, _ = pnl(pos, now)
        print(f"{coin:<12}{pos['qty']:>12.6f}{pos['avg_price']:>12.2f}{now:>12.2f}{profit:>10.2f}{pos['realized']:>10.2f}")
    print(f"\nTotal realized PnL: ${total_real:.2f}")


def main():
    parser = argparse.ArgumentParser(description="Simple crypto DCA tracker")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name, text in (("buy", "log a buy"), ("sell", "log a sell")):
        p = sub.add_parser(name, help=text)
        p.add_argument("coin", help="CoinGecko ID, e.g. bitcoin")
        p.add_argument("usd", type=float, help="USD value of the trade")
        p.add_argument("price", type=float, help="trade price in USD")
    sub.add_parser("report", help="show positions and PnL")
    args = parser.parse_args()

    if args.cmd in ("buy", "sell"):
        try:
            add_trade(args.coin, args.usd, args.price, side=args.cmd)
        except ValueError as exc:
            parser.error(str(exc))
        print(f"Logged {args.cmd}: {args.coin} ${args.usd} @ {args.price}")
    else:
        print_report()


if __name__ == "__main__":
    main()
