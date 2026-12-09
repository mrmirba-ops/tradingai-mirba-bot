import logging
import os
import analysis
import requests
import pandas as pd

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

TOKEN = os.getenv("BOT_TOKEN")
TWELVE_DATA_API_KEY = os.getenv("TWELVE_DATA_API_KEY")
def get_market_data(symbol):
    url = "https://api.twelvedata.com/time_series"

    params = {
        "symbol": symbol,
        "interval": "1min",
        "outputsize": 200,
        "apikey": TWELVE_DATA_API_KEY
    }

    response = requests.get(url, params=params, timeout=20)
    data = response.json()

    if "values" not in data:
        logging.error("Twelve Data error: %s", data)
        return None

    df = pd.DataFrame(data["values"])

    for column in ["open", "high", "low", "close"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df["volume"] = pd.to_numeric(
        df.get("volume", 0), errors="coerce"
    )

    df = df.sort_values("datetime").reset_index(drop=True)

    return df
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        ["Анализировать рынок"],
        ["О боте"]
    ]

    reply_markup = ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    )

    await update.message.reply_text(
        "Добро пожаловать в TradingAI Mirba!\n\nВыберите действие:",
        reply_markup=reply_markup
    )



async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    assets = [
        "EUR/JPY", "EUR/GBP", "EUR/CHF", "EUR/CAD",
        "EUR/AUD", "EUR/NZD", "GBP/JPY", "GBP/CHF",
        "GBP/CAD", "GBP/AUD", "GBP/NZD", "AUD/JPY",
        "AUD/CAD", "AUD/CHF", "AUD/NZD", "CAD/JPY",
        "CHF/JPY", "NZD/JPY", "EUR/USD", "USD/JPY",
        "USD/CHF", "USD/CAD", "AUD/USD", "NZD/USD",
        "XAU/USD"
    ]

    if text == "Анализировать рынок":
        keyboard = [
            ["EUR/JPY", "EUR/GBP"],
            ["EUR/CHF", "EUR/CAD"],
            ["EUR/AUD", "EUR/NZD"],
            ["GBP/JPY", "GBP/CHF"],
            ["GBP/CAD", "GBP/AUD"],
            ["GBP/NZD", "AUD/JPY"],
            ["AUD/CAD", "AUD/CHF"],
            ["AUD/NZD", "CAD/JPY"],
            ["CHF/JPY", "NZD/JPY"],
            ["EUR/USD", "USD/JPY"],
            ["USD/CHF", "USD/CAD"],
            ["AUD/USD", "NZD/USD"],
            ["XAU/USD"],
            ["Назад"]
        ]
        await update.message.reply_text(
            "Выберите актив:",
            reply_markup=ReplyKeyboardMarkup(
                keyboard, resize_keyboard=True
            )
        )

    elif text in assets:
        context.user_data["symbol"] = text
        keyboard = [["3 мүнөт", "5 мүнөт"], ["Назад"]]
        await update.message.reply_text(
            f"Актив: {text}\nЭкспирацияны тандаңыз:",
            reply_markup=ReplyKeyboardMarkup(
                keyboard, resize_keyboard=True
            )
        )

    elif text in ["3 мүнөт", "5 мүнөт"]:
        symbol = context.user_data.get("symbol")

        if not symbol:
            await update.message.reply_text("Адегенде активди тандаңыз.")
            return

        await update.message.reply_text("📊 Маалымат жүктөлүүдө...")
        df = get_market_data(symbol)

        if df is None or len(df) < 200:
            await update.message.reply_text("Маалымат алынган жок.")
            return

        result = analysis.analyze_market(df)
        await update.message.reply_text(
            f"📈 Актив: {symbol}\n"
            f"⏱ Экспирация: {text}\n"
            f"🔔 Сигнал: {result['signal']}\n"
            f"💪 Күчү: {result['strength']}\n"
            f"RSI: {result['rsi']}\n"
            f"ADX: {result['adx']}"
        f"Support: {result['support']}\n"
        f"Resistance: {result['resistance']}\n"
        )

    elif text == "Назад":
        await update.message.reply_text("Башкы менюга кайтыңыз.")
def main():
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO
    )

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler)
    )

    port = int(os.environ.get("PORT", 10000))
    url = os.environ.get("RENDER_EXTERNAL_URL")

    app.run_webhook(
        listen="0.0.0.0",
        port=port,
        url_path=TOKEN,
        webhook_url=f"{url}/{TOKEN}"
    )


if __name__ == "__main__":
    main()
