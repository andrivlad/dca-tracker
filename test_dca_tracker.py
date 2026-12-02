import pytest

from dca_tracker import add_trade, load_trades, pnl, summarize


def test_average_price_is_weighted_by_quantity():
    trades = [
        {"date": "2026-01-01", "coin": "bitcoin", "usd": 100.0, "price": 100.0},
        {"date": "2026-02-01", "coin": "bitcoin", "usd": 100.0, "price": 50.0},
    ]
    result = summarize(trades)["bitcoin"]
    assert result["invested"] == 200.0
    assert result["qty"] == 3.0
    assert result["avg_price"] == pytest.approx(66.6667, rel=1e-4)


def test_pnl():
    position = {"invested": 200.0, "qty": 3.0}
    value, profit, pct = pnl(position, 100.0)
    assert value == 300.0
    assert profit == 100.0
    assert pct == 50.0


def test_add_and_load_roundtrip(tmp_path):
    file = tmp_path / "trades.csv"
    add_trade("Ethereum", 50, 2500, path=file, day="2026-03-01")
    trades = load_trades(file)
    assert trades == [{"date": "2026-03-01", "coin": "ethereum", "usd": 50.0, "price": 2500.0}]


def test_rejects_non_positive_values(tmp_path):
    with pytest.raises(ValueError):
        add_trade("bitcoin", 0, 100, path=tmp_path / "t.csv")
