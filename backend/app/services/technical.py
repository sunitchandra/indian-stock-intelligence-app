"""Daily technical indicators; inputs must be ordered oldest to newest."""
from decimal import Decimal
from app.models.candle import Candle


def sma(values: list[Decimal], period: int) -> Decimal | None:
    return sum(values[-period:], Decimal(0)) / period if len(values) >= period else None


def ema_series(values: list[Decimal], period: int) -> list[Decimal]:
    if len(values) < period:
        return []
    current = sum(values[:period], Decimal(0)) / period
    result = [current]
    alpha = Decimal(2) / Decimal(period + 1)
    for value in values[period:]:
        current = (value - current) * alpha + current
        result.append(current)
    return result


def rsi(values: list[Decimal], period: int = 14) -> Decimal | None:
    if len(values) < period + 1:
        return None
    changes = [b - a for a, b in zip(values, values[1:])]
    gains = [max(change, Decimal(0)) for change in changes]
    losses = [max(-change, Decimal(0)) for change in changes]
    gain = sum(gains[:period], Decimal(0)) / period
    loss = sum(losses[:period], Decimal(0)) / period
    for g, l in zip(gains[period:], losses[period:]):
        gain = (gain * (period - 1) + g) / period
        loss = (loss * (period - 1) + l) / period
    if gain == 0 and loss == 0:
        return Decimal(50)
    if loss == 0:
        return Decimal(100)
    return Decimal(100) - Decimal(100) / (Decimal(1) + gain / loss)


def atr(candles: list[Candle], period: int = 14) -> Decimal | None:
    if len(candles) < period + 1:
        return None
    ranges = [max(current.high - current.low, abs(current.high - previous.close), abs(current.low - previous.close))
              for previous, current in zip(candles, candles[1:])]
    value = sum(ranges[:period], Decimal(0)) / period
    for item in ranges[period:]:
        value = (value * (period - 1) + item) / period
    return value


def macd(values: list[Decimal]) -> dict[str, Decimal | None]:
    fast = ema_series(values, 12)
    slow = ema_series(values, 26)
    if not slow:
        return {"line": None, "signal": None, "histogram": None}
    line = [f - s for f, s in zip(fast[14:], slow)]
    signals = ema_series(line, 9)
    return {"line": line[-1], "signal": signals[-1] if signals else None,
            "histogram": line[-1] - signals[-1] if signals else None}


def directional_movement(candles: list[Candle], period: int = 14) -> dict[str, Decimal | None]:
    """Wilder +DI, -DI and ADX. The first ADX needs 2 × period candles."""
    result = {"plus_di": None, "minus_di": None, "adx": None}
    if len(candles) <= period:
        return result
    true_ranges, plus_dm, minus_dm = [], [], []
    for prev, current in zip(candles, candles[1:]):
        up, down = current.high - prev.high, prev.low - current.low
        plus_dm.append(up if up > down and up > 0 else Decimal(0))
        minus_dm.append(down if down > up and down > 0 else Decimal(0))
        true_ranges.append(max(current.high - current.low, abs(current.high - prev.close), abs(current.low - prev.close)))

    tr = sum(true_ranges[:period], Decimal(0))
    plus = sum(plus_dm[:period], Decimal(0))
    minus = sum(minus_dm[:period], Decimal(0))
    dx_values = []
    for index in range(period - 1, len(true_ranges)):
        if index >= period:
            tr = tr - tr / period + true_ranges[index]
            plus = plus - plus / period + plus_dm[index]
            minus = minus - minus / period + minus_dm[index]
        plus_di = Decimal(100) * plus / tr if tr else Decimal(0)
        minus_di = Decimal(100) * minus / tr if tr else Decimal(0)
        di_sum = plus_di + minus_di
        dx_values.append(Decimal(100) * abs(plus_di - minus_di) / di_sum if di_sum else Decimal(0))
    result["plus_di"], result["minus_di"] = plus_di, minus_di
    if len(dx_values) >= period:
        value = sum(dx_values[:period], Decimal(0)) / period
        for dx in dx_values[period:]:
            value = (value * (period - 1) + dx) / period
        result["adx"] = value
    return result


def describe_trend(adx: dict[str, Decimal | None], ema20: Decimal | None, ema50: Decimal | None) -> dict[str, str]:
    strength = adx["adx"]
    plus, minus = adx["plus_di"], adx["minus_di"]
    if strength is None or plus is None or minus is None or ema20 is None or ema50 is None:
        return {"label": "insufficient_data", "explanation": "At least 50 daily candles are needed for this comparison."}
    if strength < 25:
        return {"label": "weak_or_sideways", "explanation": "ADX is below 25; directional movement is relatively weak by this heuristic."}
    if plus > minus and ema20 > ema50:
        return {"label": "upward", "explanation": "ADX is at least 25, +DI exceeds -DI, and EMA 20 is above EMA 50."}
    if minus > plus and ema20 < ema50:
        return {"label": "downward", "explanation": "ADX is at least 25, -DI exceeds +DI, and EMA 20 is below EMA 50."}
    return {"label": "mixed", "explanation": "ADX is at least 25, but directional movement and moving averages do not agree."}


def breakout_summary(candles: list[Candle], lookback: int = 20, volume_threshold: Decimal = Decimal("1.5")) -> dict:
    """Compare the latest close and volume with prior completed sessions only."""
    result = {"lookback": lookback, "volume_threshold": volume_threshold, "status": "insufficient_data",
              "latest_close": None, "previous_high": None, "previous_low": None,
              "latest_volume": None, "average_volume": None, "relative_volume": None,
              "price_breakout_up": None, "price_breakout_down": None, "unusual_volume": None}
    if len(candles) < lookback + 1:
        return result
    latest, prior = candles[-1], candles[-lookback - 1:-1]
    high, low = max(c.high for c in prior), min(c.low for c in prior)
    avg_volume = sum((Decimal(c.volume) for c in prior), Decimal(0)) / lookback
    relative = Decimal(latest.volume) / avg_volume if avg_volume > 0 else None
    result.update({"status": "available", "latest_close": latest.close, "previous_high": high,
                   "previous_low": low, "latest_volume": latest.volume, "average_volume": avg_volume,
                   "relative_volume": relative, "price_breakout_up": latest.close > high,
                   "price_breakout_down": latest.close < low,
                   "unusual_volume": relative >= volume_threshold if relative is not None else None})
    return result


def support_resistance(candles: list[Candle], lookback: int = 60, pivot_width: int = 2) -> dict:
    """Closest confirmed local low/high on either side of the last close.

    A pivot must be strictly lower/higher than the two bars on each side; the
    right-hand confirmation prevents the latest unconfirmed bars being pivots.
    """
    result = {"status": "insufficient_data", "lookback": lookback, "pivot_width": pivot_width,
              "candles_used": min(len(candles), lookback), "reference_close": None,
              "support": None, "resistance": None}
    if len(candles) < pivot_width * 2 + 1:
        return result
    window = candles[-lookback:]
    last = window[-1].close
    lows, highs = [], []
    for i in range(pivot_width, len(window) - pivot_width):
        neighbours = window[i - pivot_width:i] + window[i + 1:i + pivot_width + 1]
        if all(window[i].low < bar.low for bar in neighbours) and window[i].low <= last:
            lows.append(window[i].low)
        if all(window[i].high > bar.high for bar in neighbours) and window[i].high >= last:
            highs.append(window[i].high)
    result.update({"status": "available", "reference_close": last,
                   "support": max(lows) if lows else None,
                   "resistance": min(highs) if highs else None})
    return result


def price_momentum(closes: list[Decimal], period: int) -> dict:
    """Percentage change between the latest close and the close N sessions earlier."""
    result = {"period": period, "current_close": None, "prior_close": None, "change_percent": None}
    if len(closes) < period + 1:
        return result
    current, prior = closes[-1], closes[-period - 1]
    result.update({"current_close": current, "prior_close": prior,
                   "change_percent": ((current - prior) / prior * 100) if prior > 0 else None})
    return result


def setup_observations(indicators: dict, close: Decimal | None) -> list[dict]:
    """Evaluate exploratory research patterns, without trading recommendations."""
    breakout = indicators["breakout_20"]
    volume = breakout["relative_volume"]
    sma200 = indicators["sma_200"]
    ema20, ema50 = indicators["ema_20"], indicators["ema_50"]
    momentum20 = indicators["momentum"]["sessions_20"]["change_percent"]

    def condition(label: str, available: bool, matches: bool | None, detail: str) -> dict:
        return {"label": label, "status": ("met" if matches else "not_met") if available else "unavailable", "detail": detail}

    def setup(name: str, conditions: list[dict]) -> dict:
        statuses = [item["status"] for item in conditions]
        status = "unavailable" if "unavailable" in statuses else "conditions_met" if all(s == "met" for s in statuses) else "conditions_not_met"
        return {"name": name, "status": status, "conditions": conditions}

    return [
        setup("Swing breakout observation", [
            condition("Close above prior 20-session high", breakout["price_breakout_up"] is not None, breakout["price_breakout_up"], "Uses the previous 20 stored candles, excluding the latest."),
            condition("Volume at least 1.5× prior average", volume is not None, volume >= Decimal("1.5") if volume is not None else None, "Compares latest volume with the previous 20 stored sessions."),
            condition("20-session price change positive", momentum20 is not None, momentum20 > 0 if momentum20 is not None else None, "A positive change means the latest close is above the close 20 sessions earlier."),
        ]),
        setup("Positional trend observation", [
            condition("Close above 200-day SMA", close is not None and sma200 is not None, close > sma200 if close is not None and sma200 is not None else None, "Requires 200 stored daily closes."),
            condition("20-day EMA above 50-day EMA", ema20 is not None and ema50 is not None, ema20 > ema50 if ema20 is not None and ema50 is not None else None, "Compares the two exponential moving averages."),
            condition("20-session price change positive", momentum20 is not None, momentum20 > 0 if momentum20 is not None else None, "A positive change means the latest close is above the close 20 sessions earlier."),
        ]),
    ]


def calculate_indicators(candles: list[Candle]) -> dict:
    closes = [c.close for c in candles]
    fast, slow = ema_series(closes, 20), ema_series(closes, 50)
    directional = directional_movement(candles)
    ema20, ema50 = fast[-1] if fast else None, slow[-1] if slow else None
    result = {"sma_20": sma(closes, 20), "sma_50": sma(closes, 50), "sma_200": sma(closes, 200),
            "ema_20": fast[-1] if fast else None, "ema_50": slow[-1] if slow else None,
            "rsi_14": rsi(closes), "atr_14": atr(candles), "macd_12_26_9": macd(closes),
            "directional_14": directional, "trend": describe_trend(directional, ema20, ema50),
            "breakout_20": breakout_summary(candles), "support_resistance": support_resistance(candles),
            "momentum": {"sessions_5": price_momentum(closes, 5), "sessions_20": price_momentum(closes, 20)}}
    result["setup_observations"] = setup_observations(result, closes[-1] if closes else None)
    return result
