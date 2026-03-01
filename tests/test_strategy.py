from app.strategy import evaluate_signal


def test_hold_when_history_is_too_short():
    snapshot = evaluate_signal(
        prices=[100, 101, 102],
        short_window=2,
        long_window=5,
        threshold_pct=0.1,
    )
    assert snapshot.signal == "hold"
    assert snapshot.short_average is None
    assert snapshot.long_average is None


def test_buy_when_short_average_is_above_threshold():
    snapshot = evaluate_signal(
        prices=[100, 100, 100, 100, 105, 106, 107, 108],
        short_window=3,
        long_window=5,
        threshold_pct=0.1,
    )
    assert snapshot.signal == "buy"
    assert snapshot.short_average is not None
    assert snapshot.long_average is not None


def test_sell_when_short_average_is_below_threshold():
    snapshot = evaluate_signal(
        prices=[108, 107, 106, 105, 100, 99, 98, 97],
        short_window=3,
        long_window=5,
        threshold_pct=0.1,
    )
    assert snapshot.signal == "sell"


def test_hold_when_delta_is_inside_threshold():
    snapshot = evaluate_signal(
        prices=[100, 100.05, 100.08, 100.09, 100.1, 100.11],
        short_window=2,
        long_window=5,
        threshold_pct=0.2,
    )
    assert snapshot.signal == "hold"
