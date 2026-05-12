# System Flow Diagram – Crypto Trading Bot

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         SYSTEM ARCHITECTURE                                  │
│                  TradingView → Webhook → Python Bot → Binance Testnet        │
└─────────────────────────────────────────────────────────────────────────────┘


  ┌──────────────────────────────┐
  │        TRADINGVIEW           │
  │  ┌────────────────────────┐  │
  │  │   Pine Script Strategy │  │
  │  │  ─────────────────────│  │
  │  │  • Fast EMA (9)        │  │
  │  │  • Slow EMA (21)       │  │
  │  │  • RSI (14)            │  │
  │  └────────────┬───────────┘  │
  │               │ Signal fired  │
  │  ┌────────────▼───────────┐  │
  │  │    Alert Manager       │  │
  │  │  Condition: BUY / SELL │  │
  │  └────────────┬───────────┘  │
  └───────────────┼──────────────┘
                  │  HTTP POST (JSON payload)
                  │  {
                  │    "signal": "buy",
                  │    "symbol": "BTCUSDT",
                  │    "price":  67420.50,
                  │    "rsi":    42.3,
                  │    "timestamp": 1718000000000
                  │  }
                  │
                  ▼
  ┌──────────────────────────────┐
  │     NGROK (Tunnel)           │
  │  https://xxxx.ngrok.io       │
  │  Forwards to localhost:5000  │
  └──────────────┬───────────────┘
                 │
                 ▼
  ┌─────────────────────────────────────────────────────┐
  │              PYTHON FLASK SERVER (app.py)            │
  │                                                      │
  │  POST /webhook                                       │
  │  ┌──────────────────────────────────────────────┐   │
  │  │ 1. Receive & log raw payload                 │   │
  │  │ 2. Validate JSON & signal ('buy'/'sell')     │   │
  │  │ 3. Optional signature verification           │   │
  │  │ 4. Call exchange.execute_trade()             │   │
  │  │ 5. Log result to trades.csv                  │   │
  │  │ 6. Return HTTP 200 / 4xx / 5xx               │   │
  │  └──────────────────────────────────────────────┘   │
  │                                                      │
  │  GET /health   – liveness check                     │
  │  GET /trades   – trade history JSON                 │
  │  GET /summary  – performance stats                  │
  └────────────────────┬─────────────────────────────────┘
                       │  python-binance  (HTTPS)
                       │
                       ▼
  ┌──────────────────────────────────────────────────────┐
  │           BINANCE SPOT TESTNET                        │
  │       https://testnet.binance.vision                  │
  │                                                       │
  │  • Market BUY  order  (signal = "buy")               │
  │  • Market SELL order  (signal = "sell")              │
  │  • No real money – testnet funds only                │
  │                                                       │
  │  Response → orderId, status, executedQty             │
  └──────────────────────────────────────────────────────┘
                       │
                       ▼
  ┌──────────────────────────────────────────────────────┐
  │              LOCAL STORAGE                            │
  │                                                       │
  │  trades.csv   – full trade history (CSV)             │
  │  webhook.log  – timestamped server log               │
  └──────────────────────────────────────────────────────┘


─────────────────────────────────────────────────────────────
  LEGEND
─────────────────────────────────────────────────────────────
  ──►  HTTP / HTTPS request flow
  ──►  Data flow
  [ ]  System component
─────────────────────────────────────────────────────────────
```

## Signal Decision Logic

```
       MARKET DATA (OHLCV)
              │
    ┌─────────▼──────────┐
    │  Calculate EMA(9)  │
    │  Calculate EMA(21) │
    │  Calculate RSI(14) │
    └─────────┬──────────┘
              │
    ┌─────────▼──────────────────────────────────┐
    │  EMA(9) crosses ABOVE EMA(21)?              │
    │  AND  RSI < 70 (not overbought)?            │
    └──────┬──────────────────────┬───────────────┘
         YES                     NO
          │                       │
    ┌─────▼─────┐         ┌───────▼───────────────────────┐
    │  BUY Signal│         │  EMA(9) crosses BELOW EMA(21)?│
    └─────┬─────┘         │  AND  RSI > 30 (not oversold)?│
          │               └──────┬──────────────┬──────────┘
          │                    YES               NO
          │                     │                │
          │              ┌──────▼──────┐    ┌────▼────┐
          │              │ SELL Signal  │    │  HOLD   │
          │              └──────┬──────┘    └─────────┘
          │                     │
          └──────────┬──────────┘
                     │
              TradingView Alert fires
              JSON payload → Webhook
```
