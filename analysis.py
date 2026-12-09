
import pandas as pd
import ta


def candle_patterns(df):
    patterns = []

    if len(df) < 3:
        return patterns

    o = df["open"]
    c = df["close"]
    h = df["high"]
    l = df["low"]

    # Bullish Engulfing
    if (
        c.iloc[-2] < o.iloc[-2]
        and c.iloc[-1] > o.iloc[-1]
        and o.iloc[-1] <= c.iloc[-2]
        and c.iloc[-1] >= o.iloc[-2]
    ):
        patterns.append("Bullish Engulfing")

    # Bearish Engulfing
    if (
        c.iloc[-2] > o.iloc[-2]
        and c.iloc[-1] < o.iloc[-1]
        and o.iloc[-1] >= c.iloc[-2]
        and c.iloc[-1] <= o.iloc[-2]
    ):
        patterns.append("Bearish Engulfing")

    body = abs(c.iloc[-1] - o.iloc[-1])
    lower_wick = min(o.iloc[-1], c.iloc[-1]) - l.iloc[-1]
    upper_wick = h.iloc[-1] - max(o.iloc[-1], c.iloc[-1])

    if body > 0 and lower_wick >= body * 2:
        patterns.append("Bullish Pin Bar")

    if body > 0 and upper_wick >= body * 2:
        patterns.append("Bearish Pin Bar")

    return patterns


def find_support_resistance(df, period=50):
    recent = df.tail(period)

    support = float(recent["low"].min())
    resistance = float(recent["high"].max())

    return {
        "support": round(support, 5),
        "resistance": round(resistance, 5)
    }


def analyze_market(df):

    required = {"open", "high", "low", "close", "volume"}

    if not required.issubset(df.columns):
        return {
            "signal": "WAIT",
            "strength": 0,
            "reason": "Missing market data"
        }

    if len(df) < 200:
        return {
            "signal": "WAIT",
            "strength": 0,
            "reason": "Маалымат жетишсиз"
        }

    df = df.copy()

    close = df["close"]
    high = df["high"]
    low = df["low"]

    ema9 = ta.trend.ema_indicator(close, 9)
    ema21 = ta.trend.ema_indicator(close, 21)
    ema50 = ta.trend.ema_indicator(close, 50)
    ema200 = ta.trend.ema_indicator(close, 200)

    rsi = ta.momentum.rsi(close, 14)

    macd = ta.trend.MACD(close)
    macd_line = macd.macd()
    macd_signal = macd.macd_signal()

    adx = ta.trend.ADXIndicator(
        high, low, close, 14
    ).adx()

    if any(pd.isna(x.iloc[-1]) for x in [
        ema9, ema21, ema50, ema200,
        rsi, macd_line, macd_signal, adx
    ]):
        return {
            "signal": "WAIT",
            "strength": 0,
            "reason": "Индикаторлор даяр эмес"
        }

    bullish = 0
    bearish = 0

    if ema9.iloc[-1] > ema21.iloc[-1]:
        bullish += 15
    elif ema9.iloc[-1] < ema21.iloc[-1]:
        bearish += 15

    if ema21.iloc[-1] > ema50.iloc[-1]:
        bullish += 15
    elif ema21.iloc[-1] < ema50.iloc[-1]:
        bearish += 15

    if close.iloc[-1] > ema200.iloc[-1]:
        bullish += 15
    elif close.iloc[-1] < ema200.iloc[-1]:
        bearish += 15

    if rsi.iloc[-1] > 55:
        bullish += 10
    elif rsi.iloc[-1] < 45:
        bearish += 10

    if macd_line.iloc[-1] > macd_signal.iloc[-1]:
        bullish += 15
    elif macd_line.iloc[-1] < macd_signal.iloc[-1]:
        bearish += 15

    if adx.iloc[-1] > 20:
        if bullish > bearish:
            bullish += 10
        elif bearish > bullish:
            bearish += 10

    levels = find_support_resistance(df)
    patterns = candle_patterns(df)

    if "Bullish Engulfing" in patterns:
        bullish += 10

    if "Bearish Engulfing" in patterns:
        bearish += 10

    if "Bullish Pin Bar" in patterns:
        bullish += 5

    if "Bearish Pin Bar" in patterns:
        bearish += 5

    if bullish >= 50 and bullish > bearish:
        signal = "CALL"
        strength = bullish

    elif bearish >= 50 and bearish > bullish:
        signal = "PUT"
        strength = bearish

    else:
        signal = "WAIT"
        strength = max(bullish, bearish)

    return {
        "signal": signal,
        "strength": min(strength, 100),
        "bullish_score": bullish,
        "bearish_score": bearish,
        "rsi": round(float(rsi.iloc[-1]), 2),
        "adx": round(float(adx.iloc[-1]), 2),
        "patterns": patterns,
        "support": levels["support"],
        "resistance": levels["resistance"]
    }
