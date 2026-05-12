"""
Crypto Trading Bot – Webhook Server
====================================
Receives TradingView alerts and executes demo trades on Binance Spot Testnet.

Endpoints
---------
POST /webhook       – TradingView sends JSON alerts here
GET  /              – web dashboard (UI)
GET  /health        – liveness check
GET  /balances      – returns USDT and BTC testnet balances
GET  /trades        – returns recent trade history (JSON)
GET  /summary       – returns performance summary
"""

import logging
import json
import hmac
import hashlib
from datetime import datetime

from flask import Flask, request, jsonify, render_template

from config import Config
from exchange import BinanceTestnet
from trade_logger import TradeLogger

# ── Logging setup ─────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    handlers=[
        logging.FileHandler("webhook.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

# ── Flask app ─────────────────────────────────────────────────────────────────
app = Flask(__name__)

config        = Config()
exchange      = BinanceTestnet(config.API_KEY, config.API_SECRET)
trade_logger  = TradeLogger(config.TRADE_LOG_FILE)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _verify_secret(payload: bytes, received_sig: str) -> bool:
    """Optional HMAC-SHA256 verification of the webhook payload."""
    if not config.WEBHOOK_SECRET:
        return True  # secret not configured → skip verification
    expected = hmac.new(
        config.WEBHOOK_SECRET.encode(),
        payload,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, received_sig or "")


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/", methods=["GET"])
def dashboard():
    """Serve the web dashboard."""
    return render_template("index.html")


@app.route("/balances", methods=["GET"])
def balances():
    """Return USDT and BTC testnet balances."""
    try:
        usdt = exchange.get_balance("USDT")
        btc  = exchange.get_balance("BTC")
        return jsonify({"USDT": usdt, "BTC": btc})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 500


@app.route("/webhook", methods=["POST"])
def webhook():
    """Main entry point for TradingView webhook alerts."""
    raw_body = request.get_data()
    logger.info("─── Webhook received ───────────────────────────────")
    logger.info("Remote addr : %s", request.remote_addr)
    logger.info("Payload     : %s", raw_body.decode("utf-8", errors="replace"))

    # Optional secret verification
    sig = request.headers.get("X-Signature", "")
    if not _verify_secret(raw_body, sig):
        logger.warning("Webhook signature mismatch – rejected.")
        return jsonify({"error": "Invalid signature"}), 403

    # Parse JSON
    data = request.get_json(silent=True)
    if not data:
        logger.error("Could not parse JSON payload.")
        return jsonify({"error": "Invalid or missing JSON body"}), 400

    signal   = str(data.get("signal", "")).lower().strip()
    symbol   = str(data.get("symbol", config.DEFAULT_SYMBOL)).upper().strip()
    price    = data.get("price")
    rsi_val  = data.get("rsi")

    # Validate signal
    if signal not in ("buy", "sell"):
        logger.error("Unknown signal value: '%s'", signal)
        return jsonify({"error": f"Signal must be 'buy' or 'sell', got '{signal}'"}), 422

    # ── Execute trade ─────────────────────────────────────────────────────────
    order  = None
    error  = None
    try:
        order = exchange.execute_trade(signal, symbol, config.TRADE_QUANTITY)
    except Exception as exc:
        error = str(exc)
        logger.error("Trade execution failed: %s", error)

    # ── Log result ────────────────────────────────────────────────────────────
    trade_logger.log_trade({
        "timestamp":               datetime.utcnow().isoformat(),
        "signal":                  signal,
        "symbol":                  symbol,
        "trigger_price":           price,
        "rsi_at_signal":           rsi_val,
        "quantity":                config.TRADE_QUANTITY,
        "order_id":                order.get("orderId")           if order else "",
        "order_status":            order.get("status")            if order else "",
        "executed_qty":            order.get("executedQty")       if order else "",
        "cummulative_quote_qty":   order.get("cummulativeQuoteQty") if order else "",
        "error":                   error or "",
    })

    if error:
        return jsonify({"success": False, "error": error}), 500

    logger.info("Trade successful: orderId=%s status=%s", order.get("orderId"), order.get("status"))
    return jsonify({"success": True, "order": order}), 200


@app.route("/health", methods=["GET"])
def health():
    """Simple liveness probe."""
    return jsonify({
        "status":    "running",
        "timestamp": datetime.utcnow().isoformat(),
        "exchange":  "Binance Spot Testnet",
        "symbol":    config.DEFAULT_SYMBOL,
        "quantity":  config.TRADE_QUANTITY,
    })


@app.route("/trades", methods=["GET"])
def trades():
    """Return trade history (newest first). Optional ?limit=N query param."""
    limit = request.args.get("limit", type=int)
    return jsonify(trade_logger.get_trades(limit=limit))


@app.route("/summary", methods=["GET"])
def summary():
    """Return a performance summary."""
    return jsonify(trade_logger.get_summary())


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    logger.info("Starting Crypto Trading Bot – Binance Spot Testnet")
    logger.info("Listening on %s:%s", config.HOST, config.PORT)
    logger.info("Webhook URL: http://<your-ngrok-url>/webhook")
    app.run(host=config.HOST, port=config.PORT, debug=False)
