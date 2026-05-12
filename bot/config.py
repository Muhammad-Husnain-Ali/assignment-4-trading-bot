import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Binance Testnet API credentials
    # Get yours at: https://testnet.binance.vision/
    API_KEY    = os.getenv("BINANCE_API_KEY",    "your_testnet_api_key_here")
    API_SECRET = os.getenv("BINANCE_API_SECRET", "your_testnet_api_secret_here")

    # Trading settings
    DEFAULT_SYMBOL   = os.getenv("DEFAULT_SYMBOL",   "BTCUSDT")
    TRADE_QUANTITY   = float(os.getenv("TRADE_QUANTITY", "0.001"))  # BTC
    WEBHOOK_SECRET   = os.getenv("WEBHOOK_SECRET", "")             # optional shared secret

    # Server settings
    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", "5000"))

    # Storage
    TRADE_LOG_FILE = os.getenv("TRADE_LOG_FILE", "trades.csv")
    WEBHOOK_LOG    = os.getenv("WEBHOOK_LOG",    "webhook.log")
