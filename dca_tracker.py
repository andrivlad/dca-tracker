"""DCA Tracker: a tiny CLI to log crypto buys and see average entry price and PnL.

Coin names are CoinGecko IDs (e.g. bitcoin, ethereum, solana).
Prices come from the public CoinGecko API, no API key needed.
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
FIELDS = ["date", "coin", "usd", "price"]
API_URL = "https://api.coingecko.com/api/v3/simple/price"


def load_trades(path=DATA_FILE):
    """Read all logged trades from a CSV file."""
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return [
            {
                "date": row["date"],
                "coin": row["coin"],
                "usd": float(row["usd"]),
                "price": float(row["price"]),
            }
            for row in csv.DictReader(f)
        ]


def add_trade(coin, usd, price, path=DATA_FILE, day=None):
    """Append one buy to the CSV file (creates it with a header if needed)."""
    if usd <= 0 or price <= 0:
        raise ValueError("usd and price must be positive")
    path = Path(path)
    is_new = not path.exists()
    with path.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow(
            {
                "date": day or date.today().isoformat(),
                "coin": coin.lower(),
                "usd": usd,
                "price": price,
            }
        )


def summarize(trades):
    """Return invested USD, quantity and average buy price per coin."""
    totals = defaultdict(lambda: {"invested": 0.0, "qty": 0.0})
    for t in trades:
        totals[t["coin"]]["invested"] += t["usd"]
        totals[t["coin"]]["qty"] += t["usd"] / t["price"]
    return {
        coin: {**s, "avg_price": s["invested"] / s["qty"]}
        for coin, s in totals.items()
    }


def fetch_prices(coins):
    """Get current USD prices for a list of CoinGecko IDs."""
    query = urlencode({"ids": ",".join(coins), "vs_currencies": "usd"})
    with urlopen(f"{API_URL}?{query}", timeout=10) as resp:
        data = json.load(resp)
    return {c: data[c]["usd"] for c in coins if c in data}


def pnl(position, current_price):
    """Return (current value, profit in USD, profit in %) for one position."""
    value = position["qty"] * current_price
    profit = value - position["invested"]
    return value, profit, profit / position["invested"] * 100


def print_report(path=DATA_FILE):
    summary = summarize(load_trades(path))
    if not summary:
        print("No trades yet. Add one with: python dca_tracker.py add bitcoin 100 95000")
        return
    prices = fetch_prices(list(summary))
    print(f"{'coin':<12}{'invested':>10}{'avg price':>12}{'now':>12}{'PnL $':>10}{'PnL %':>8}")
    for coin, pos in sorted(summary.items()):
        now = prices.get(coin)
        if now is None:
            print(f"{coin:<12}{pos['invested']:>10.2f}{pos['avg_price']:>12.2f}{'n/a':>12}")
            continue
        _, profit, pct = pnl(pos, now)
        print(f"{coin:<12}{pos['invested']:>10.2f}{pos['avg_price']:>12.2f}{now:>12.2f}{profit:>10.2f}{pct:>7.1f}%")


def main():
    parser = argparse.ArgumentParser(description="Simple crypto DCA tracker")
    sub = parser.add_subparsers(dest="cmd", required=True)
    add = sub.add_parser("add", help="log a buy")
    add.add_argument("coin", help="CoinGecko ID, e.g. bitcoin")
    add.add_argument("usd", type=float, help="amount spent in USD")
    add.add_argument("price", type=float, help="buy price in USD")
    sub.add_parser("report", help="show positions and PnL")
    args = parser.parse_args()

    if args.cmd == "add":
        add_trade(args.coin, args.usd, args.price)
        print(f"Logged: {args.coin} ${args.usd} @ {args.price}")
    else:
        print_report()


if __name__ == "__main__":
    main()
