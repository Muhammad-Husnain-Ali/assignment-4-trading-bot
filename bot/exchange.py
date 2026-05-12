import logging
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException

logger = logging.getLogger(__name__)

# Binance Testnet base URL
TESTNET_URL = "https://testnet.binance.vision/api"


class BinanceTestnet:
    """Wrapper around python-binance pointing at the Spot Testnet."""

    def __init__(self, api_key: str, api_secret: str):
        self.client = Client(api_key, api_secret, testnet=True)
        # Override base URL to ensure testnet endpoint
        self.client.API_URL = TESTNET_URL
        logger.info("BinanceTestnet client initialised (Spot Testnet)")

    # ── Account info ──────────────────────────────────────────────────────────

    def get_balance(self, asset: str = "USDT") -> float:
        """Return free balance for the given asset."""
        try:
            balance = self.client.get_asset_balance(asset=asset)
            if balance is None:
                raise ValueError(f"Asset '{asset}' not found in account.")
            return float(balance["free"])
        except BinanceAPIException as exc:
            logger.error("Binance API error fetching balance: %s", exc)
            raise

    def get_symbol_info(self, symbol: str) -> dict:
        """Return exchange symbol info (for lot-size validation)."""
        info = self.client.get_symbol_info(symbol)
        if info is None:
            raise ValueError(f"Unknown symbol: {symbol}")
        return info

    # ── Order execution ───────────────────────────────────────────────────────

    def execute_trade(self, signal: str, symbol: str, quantity: float) -> dict:
        """
        Place a market order on the testnet.

        signal   : 'buy' or 'sell'
        symbol   : e.g. 'BTCUSDT'
        quantity : base-asset amount (e.g. 0.001 BTC)
        """
        signal = signal.lower()
        if signal not in ("buy", "sell"):
            raise ValueError(f"Invalid signal '{signal}'. Must be 'buy' or 'sell'.")

        try:
            if signal == "buy":
                order = self.client.order_market_buy(
                    symbol=symbol,
                    quantity=quantity,
                )
                logger.info("Market BUY placed: %s", order)
            else:
                order = self.client.order_market_sell(
                    symbol=symbol,
                    quantity=quantity,
                )
                logger.info("Market SELL placed: %s", order)

            return order

        except BinanceAPIException as exc:
            logger.error("Binance API error placing order: code=%s msg=%s", exc.code, exc.message)
            # Translate common error codes to human-readable messages
            friendly = {
                -2010: "Insufficient balance to place order.",
                -1121: f"Invalid symbol '{symbol}'.",
                -1100: "Bad request parameter.",
                -1013: "Quantity below minimum lot size.",
            }.get(exc.code, str(exc))
            raise RuntimeError(friendly) from exc

        except BinanceOrderException as exc:
            logger.error("Order exception: %s", exc)
            raise RuntimeError(str(exc)) from exc

    # ── Open positions / orders ───────────────────────────────────────────────

    def get_open_orders(self, symbol: str) -> list:
        try:
            return self.client.get_open_orders(symbol=symbol)
        except BinanceAPIException as exc:
            logger.error("Error fetching open orders: %s", exc)
            raise

    def get_recent_trades(self, symbol: str, limit: int = 10) -> list:
        try:
            return self.client.get_my_trades(symbol=symbol, limit=limit)
        except BinanceAPIException as exc:
            logger.error("Error fetching recent trades: %s", exc)
            raise
