from decimal import Decimal as D
from types import SimpleNamespace
from app.services.technical import atr, breakout_summary, calculate_indicators, directional_movement, describe_trend, ema_series, price_momentum, rsi, sma, support_resistance


def test_moving_averages_use_sma_seed_and_insufficient_history():
    values = list(map(D, [1, 2, 3, 4, 5]))
    assert sma(values, 3) == D(4)
    assert ema_series(values, 3) == [D(2), D(3), D(4)]
    assert sma(values, 6) is None


def test_rsi_wilder_edge_cases():
    assert rsi([D(10)] * 15) == D(50)
    assert rsi(list(map(D, range(15)))) == D(100)
    assert rsi(list(map(D, range(15, 0, -1)))) == D(0)
    assert rsi([D(1)] * 14) is None


def test_atr_wilder_and_no_lookback():
    candles = [SimpleNamespace(high=D(11), low=D(9), close=D(10)) for _ in range(15)]
    assert atr(candles) == D(2)
    assert atr(candles[:14]) is None
    assert calculate_indicators([])["macd_12_26_9"]["signal"] is None


def test_directional_movement_wilder_warmup_and_flat_prices():
    candles = [SimpleNamespace(high=D(10 + i), low=D(8 + i), close=D(9 + i)) for i in range(28)]
    assert directional_movement(candles[:14])["plus_di"] is None
    assert directional_movement(candles[:27])["adx"] is None
    result = directional_movement(candles)
    assert result["adx"] == D(100)
    assert result["minus_di"] == D(0)
    flat = [SimpleNamespace(high=D(10), low=D(10), close=D(10)) for _ in range(28)]
    assert directional_movement(flat) == {"plus_di": D(0), "minus_di": D(0), "adx": D(0)}


def test_trend_requires_agreement_and_marks_weak_adx():
    assert describe_trend({"adx": D(30), "plus_di": D(40), "minus_di": D(10)}, D(110), D(100))["label"] == "upward"
    assert describe_trend({"adx": D(30), "plus_di": D(10), "minus_di": D(40)}, D(90), D(100))["label"] == "downward"
    assert describe_trend({"adx": D(30), "plus_di": D(40), "minus_di": D(10)}, D(90), D(100))["label"] == "mixed"
    assert describe_trend({"adx": D(20), "plus_di": D(40), "minus_di": D(10)}, D(110), D(100))["label"] == "weak_or_sideways"


def test_breakout_uses_prior_candles_not_latest_high_and_handles_zero_volume():
    prior = [SimpleNamespace(high=D(110), low=D(90), close=D(100), volume=100) for _ in range(20)]
    latest = SimpleNamespace(high=D(125), low=D(105), close=D(115), volume=150)
    result = breakout_summary(prior + [latest])
    assert result["previous_high"] == D(110)
    assert result["price_breakout_up"] is True
    assert result["price_breakout_down"] is False
    assert result["relative_volume"] == D("1.5")
    assert result["unusual_volume"] is True
    latest.close = D(110)
    assert breakout_summary(prior + [latest])["price_breakout_up"] is False
    assert breakout_summary(prior)["status"] == "insufficient_data"
    for bar in prior:
        bar.volume = 0
    assert breakout_summary(prior + [latest])["unusual_volume"] is None


def test_downward_breakout_and_low_volume_are_independent():
    prior = [SimpleNamespace(high=D(110), low=D(90), close=D(100), volume=100) for _ in range(20)]
    latest = SimpleNamespace(high=D(95), low=D(80), close=D(85), volume=50)
    result = breakout_summary(prior + [latest])
    assert result["price_breakout_down"] is True
    assert result["unusual_volume"] is False


def test_support_resistance_confirmed_pivots_and_short_history():
    bars = [SimpleNamespace(high=D(h), low=D(l), close=D(c)) for h, l, c in [
        (12, 9, 10), (13, 8, 10), (15, 5, 10), (14, 8, 10), (13, 9, 10),
        (16, 8, 10), (13, 9, 10), (12, 8, 10), (13, 7, 10), (12, 8, 10), (13, 9, 10)]]
    result = support_resistance(bars)
    assert result["support"] == D(7)
    assert result["resistance"] == D(15)
    assert support_resistance(bars[:4])["status"] == "insufficient_data"
    flat = [SimpleNamespace(high=D(10), low=D(10), close=D(10)) for _ in range(5)]
    assert support_resistance(flat)["support"] is None
    assert support_resistance(flat)["resistance"] is None


def test_price_momentum_compares_n_sessions_and_handles_invalid_denominator():
    assert price_momentum([D(100), D(102), D(99), D(100), D(102), D(105)], 5)["change_percent"] == D(5)
    assert price_momentum([D(100)] * 5, 5)["change_percent"] is None
    assert price_momentum([D(0)] + [D(10)] * 5, 5)["change_percent"] is None
    assert price_momentum([D(100)] + [D(90)] * 5, 5)["change_percent"] == D(-10)


def test_setups_distinguish_missing_conditions_from_false_conditions():
    missing = calculate_indicators([])["setup_observations"]
    assert all(item["status"] == "unavailable" for item in missing)
    candles = [SimpleNamespace(high=D(110), low=D(90), close=D(100), volume=100) for _ in range(20)]
    candles.append(SimpleNamespace(high=D(125), low=D(100), close=D(120), volume=200))
    swing, positional = calculate_indicators(candles)["setup_observations"]
    assert swing["status"] == "conditions_met"
    assert all(item["status"] == "met" for item in swing["conditions"])
    assert positional["status"] == "unavailable"
    candles[-1].volume = 10
    assert calculate_indicators(candles)["setup_observations"][0]["status"] == "conditions_not_met"
