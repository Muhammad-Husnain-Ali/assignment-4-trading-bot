# Crypto Trading Bot — Assignment 4

**Name:** Husnain Ali
**Roll No:** 22L-6562

---

## What I Built

For this assignment I developed a fully automated crypto trading bot that listens for signals from TradingView and executes demo trades on **Binance Spot Testnet**. I used Pine Script to generate Buy/Sell signals based on EMA crossover and RSI, a Python Flask server to receive those signals via webhook, and the Binance Testnet API to place real (demo) market orders — no real money involved at any point.

---

## Project Structure

```
Assignmnet/
├── pine_script/
│   └── ema_rsi_strategy.pine   ← My TradingView Pine Script (submitted as .txt)
├── bot/
│   ├── app.py                  ← My Flask webhook server + dashboard UI
│   ├── exchange.py             ← My Binance Testnet integration
│   ├── trade_logger.py         ← My CSV trade history logger
│   ├── config.py               ← Settings loaded from .env
│   ├── requirements.txt        ← Python dependencies I used
│   ├── .env.example            ← Copy to .env and add your keys
│   ├── trades.csv              ← Auto-generated trade log
│   ├── webhook.log             ← Auto-generated server log
│   └── templates/
│       └── index.html          ← My web dashboard UI
└── docs/
    ├── report.md               ← My 4-page documentation report
    └── system_flow_diagram.md  ← My system architecture diagram
```

---

## My Trading Strategy

I chose an **EMA Crossover + RSI Filter** strategy on BTCUSDT. The idea is simple — when the short-term trend crosses above the long-term trend and the market isn't overbought, I enter a buy. The RSI filter helps me avoid entering bad trades during extreme market conditions.

| Signal | Condition I defined |
|--------|---------------------|
| BUY    | EMA(9) crosses above EMA(21) AND RSI < 70 |
| SELL   | EMA(9) crosses below EMA(21) AND RSI > 30 |

---

## How to Run My Bot

### Step 1 — Get Binance Testnet API Keys
1. Go to [testnet.binance.vision](https://testnet.binance.vision/)
2. Log in with GitHub
3. Click **Generate HMAC_SHA256 Key**
4. Copy the API Key and Secret

### Step 2 — Install Dependencies
```bash
cd bot
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Step 3 — Configure Environment
```bash
cp .env.example .env
# Open .env and paste your testnet API key and secret
```

### Step 4 — Start My Server
```bash
python app.py
# My bot is now running on http://localhost:5001
```

### Step 5 — Open My Dashboard
Visit [http://localhost:5001](http://localhost:5001) in your browser to see live balances, trade history, and the webhook URL.

### Step 6 — Expose via ngrok
```bash
ngrok http 5001
# Copy the https://xxxx.ngrok-free.app URL — this is my webhook URL for TradingView
```

### Step 7 — Set Up TradingView Alert
1. Load `pine_script/ema_rsi_strategy.pine` in TradingView
2. Create an Alert on the strategy
3. Set **Webhook URL** to `https://xxxx.ngrok-free.app/webhook`
4. Set **Message** to `{{strategy.order.alert_message}}`

---

## My API Endpoints

| Method | Endpoint    | What it does                             |
|--------|-------------|------------------------------------------|
| GET    | `/`         | My web dashboard UI                      |
| GET    | `/health`   | Check if my server is running            |
| GET    | `/balances` | Show live USDT and BTC testnet balances  |
| GET    | `/trades`   | Return my full trade history as JSON     |
| GET    | `/summary`  | Show buy / sell / error counts           |
| POST   | `/webhook`  | Receive TradingView JSON alerts          |

### Webhook Payload My Bot Expects
```json
{
  "signal": "buy",
  "symbol": "BTCUSDT",
  "price": 67420.50,
  "rsi": 42.3,
  "timestamp": 1718000000000
}
```

---

## Error Handling I Implemented

| Scenario | What my bot returns |
|----------|---------------------|
| Malformed JSON body | 400 Bad Request |
| Signal is not `buy` or `sell` | 422 with a clear error message |
| Invalid trading symbol | 500 with `"Invalid symbol"` message |
| Insufficient testnet balance | 500 with `"Insufficient balance"` message |

All errors are timestamped in `webhook.log` and saved as a row in `trades.csv` so I can review every failed attempt too.

---

## Testing My Bot Without TradingView

I can simulate TradingView alerts using curl:

```bash
# Simulate a BUY signal
curl -X POST http://localhost:5001/webhook \
  -H "Content-Type: application/json" \
  -d '{"signal":"buy","symbol":"BTCUSDT","price":67000,"rsi":45}'

# Simulate a SELL signal
curl -X POST http://localhost:5001/webhook \
  -H "Content-Type: application/json" \
  -d '{"signal":"sell","symbol":"BTCUSDT","price":68000,"rsi":65}'
```

---

## Libraries I Used

| Package | Why I used it |
|---------|---------------|
| `flask` | To build my webhook server and serve the dashboard |
| `python-binance` | To connect to Binance Testnet and place orders |
| `python-dotenv` | To load my API keys from a `.env` file securely |

---

## Important Notes

- I used `testnet=True` in my Binance client — no real funds are ever touched.
- My `.env` file is excluded from version control via `.gitignore` to keep API keys safe.
- Port 5000 is reserved by macOS AirPlay so I used port 5001.
