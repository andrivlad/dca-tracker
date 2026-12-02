# DCA Tracker

A tiny command-line tool to log crypto buys and see your average entry price and PnL.
No API keys, no dependencies: just Python 3.9+.

## Usage

```bash
# log a buy: coin (CoinGecko ID), amount in USD, buy price
python dca_tracker.py add bitcoin 100 95000
python dca_tracker.py add bitcoin 100 88000

# show positions with live prices
python dca_tracker.py report
```

Example output:

```
coin         invested   avg price         now     PnL $   PnL %
bitcoin        200.00    91428.57    97000.00     12.19    6.1%
```

Trades are stored locally in `trades.csv`.

## How it works

For each coin the tracker sums USD spent and coin quantity bought
(`usd / price` per trade), so the average price is weighted by quantity,
which is how real DCA cost basis works. Current prices come from the public
CoinGecko API.

## Tests

```bash
pip install pytest
pytest
```

## Ideas

- Export a PnL chart
- Support selling and realized PnL
- Add other price sources
