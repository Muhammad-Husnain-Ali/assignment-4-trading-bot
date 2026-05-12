import csv
import json
import os
import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)

FIELDNAMES = [
    "timestamp",
    "signal",
    "symbol",
    "trigger_price",
    "rsi_at_signal",
    "quantity",
    "order_id",
    "order_status",
    "executed_qty",
    "cummulative_quote_qty",
    "error",
]


class TradeLogger:
    """Persists every trade attempt (success or failure) to a CSV file."""

    def __init__(self, filepath: str = "trades.csv"):
        self.filepath = filepath
        self._ensure_file()

    def _ensure_file(self):
        if not os.path.exists(self.filepath):
            with open(self.filepath, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
                writer.writeheader()
            logger.info("Created trade log: %s", self.filepath)

    def log_trade(self, record: dict):
        """Append a trade record. Missing fields are filled with empty string."""
        row = {field: record.get(field, "") for field in FIELDNAMES}
        row["timestamp"] = row["timestamp"] or datetime.utcnow().isoformat()

        with open(self.filepath, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writerow(row)

        logger.info("Trade logged: %s", json.dumps(row))

    def get_trades(self, limit: Optional[int] = None) -> list:
        """Return all logged trades as a list of dicts (newest first)."""
        if not os.path.exists(self.filepath):
            return []

        with open(self.filepath, "r", newline="") as f:
            reader = csv.DictReader(f)
            trades = list(reader)

        trades.reverse()
        return trades[:limit] if limit else trades

    def get_summary(self) -> dict:
        """Return a quick performance summary."""
        trades = self.get_trades()
        buys  = [t for t in trades if t["signal"] == "buy"  and not t["error"]]
        sells = [t for t in trades if t["signal"] == "sell" and not t["error"]]
        errors = [t for t in trades if t["error"]]

        return {
            "total_trades":      len(trades),
            "successful_buys":   len(buys),
            "successful_sells":  len(sells),
            "errors":            len(errors),
        }
