import pytest

from dca_tracker import add_trade, load_trades, pnl, summarize


def trade(side, usd, price, coin="bitcoin"):
    return {"date": "2026-01-01", "coin": coin, "side": side, "usd": usd, "price": price}


def test_average_price_is_weighted_by_quantity():
    result = summarize([trade("buy", 100, 100), trade("buy", 100, 50)])["bitcoin"]
    assert result["invested"] == 200.0
    assert result["qty"] == 3.0
    assert result["avg_price"] == pytest.approx(66.6667, rel=1e-4)


def test_pnl():
    value, profit, pct = pnl({"invested": 200.0, "qty": 3.0}, 100.0)
    assert (value, profit, pct) == (300.0, 100.0, 50.0)


def test_partial_sell_realizes_profit_and_keeps_average_price():
    # buy 3 BTC at avg 66.67, sell 1 BTC at 100 -> realized 33.33
    trades = [trade("buy", 100, 100), trade("buy", 100, 50), trade("sell", 100, 100)]
    result = summarize(trades)["bitcoin"]
    assert result["realized"] == pytest.approx(33.3333, rel=1e-4)
    assert result["qty"] == pytest.approx(2.0)
    assert result["avg_price"] == pytest.approx(66.6667, rel=1e-4)


def test_full_sell_closes_position():
    result = summarize([trade("buy", 100, 100), trade("sell", 150, 150)])["bitcoin"]
    assert result["qty"] == 0.0
    assert result["avg_price"] is None
    assert result["realized"] == pytest.approx(50.0)


def test_selling_more_than_held_raises():
    with pytest.raises(ValueError):
        summarize([trade("buy", 100, 100), trade("sell", 200, 100)])


def test_add_and_load_roundtrip(tmp_path):
    file = tmp_path / "trades.csv"
    add_trade("Ethereum", 50, 2500, path=file, day="2026-03-01")
    assert load_trades(file) == [
        {"date": "2026-03-01", "coin": "ethereum", "side": "buy", "usd": 50.0, "price": 2500.0}
    ]


def test_old_csv_without_side_column_counts_as_buys(tmp_path):
    file = tmp_path / "trades.csv"
    file.write_text("date,coin,usd,price\n2026-01-01,bitcoin,100,100\n")
    assert load_trades(file)[0]["side"] == "buy"


def test_add_sell_validates_holdings(tmp_path):
    file = tmp_path / "trades.csv"
    add_trade("bitcoin", 100, 100, path=file)
    with pytest.raises(ValueError):
        add_trade("bitcoin", 500, 100, side="sell", path=file)
    add_trade("bitcoin", 50, 100, side="sell", path=file)
    assert len(load_trades(file)) == 2


def test_rejects_non_positive_values(tmp_path):
    with pytest.raises(ValueError):
        add_trade("bitcoin", 0, 100, path=tmp_path / "t.csv")
