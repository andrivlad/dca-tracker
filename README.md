# DCA Tracker

A tiny command-line tool to log crypto buys and sells and see your average entry
price, realized PnL and unrealized PnL. No API keys, no dependencies: just Python 3.9+.

## Usage

```bash
# log a buy: coin (CoinGecko ID), USD value, price
python dca_tracker.py buy bitcoin 100 95000
python dca_tracker.py buy bitcoin 100 88000

# log a sell: coin, USD value received, price
python dca_tracker.py sell bitcoin 50 100000

# show positions with live prices
python dca_tracker.py report
```

Example output:

```
coin                held   avg price         now  unreal $    real $
bitcoin         0.002081    91428.57    97000.00     11.60      4.51

Total realized PnL: $4.51
```

Trades are stored locally in `trades.csv`. Older files without the `side` column
still work: those rows are treated as buys. (`add` was renamed to `buy`.)

## How it works

Trades are replayed in order using the **average-cost method**:

- a buy adds `usd / price` coins and `usd` to the cost basis
- a sell removes coins at the current average price; the difference between
  the sale proceeds and that cost is the realized PnL
- unrealized PnL is the remaining position valued at the live CoinGecko price

Selling more than you hold is rejected.

## Tests

```bash
pip install pytest
pytest
```

## Ideas

- Export a PnL chart
- Support fees
- Add other price sources
