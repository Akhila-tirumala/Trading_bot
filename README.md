# Binance Futures Testnet Trading Bot

A clean, production-ready Python CLI application for placing and managing orders on
the **Binance Futures Testnet (USDT-M)**.

---

## Features

| Feature | Details |
|---|---|
| Order types | MARKET, LIMIT, STOP\_MARKET, STOP\_LIMIT |
| Sides | BUY, SELL |
| Input validation | symbol, side, type, quantity, price, stop\_price |
| Structured logging | Rotating file log + console (DEBUG→file, INFO→console) |
| Error handling | ValidationError, BinanceAPIError, network failures |
| Extra commands | `balance`, `open-orders`, `cancel` |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, HTTP, error handling)
│   ├── orders.py          # Order placement logic + pretty output
│   ├── validators.py      # Input validation (raises ValidationError)
│   ├── logging_config.py  # Rotating file + console logger setup
│   └── cli.py             # argparse CLI entry point
├── logs/
│   └── trading_bot.log    # Auto-created on first run
├── README.md
└── requirements.txt
```

---

## Setup

### 1. Clone / download

```bash
git clone https://github.com/<your-username>/trading-bot.git
cd trading-bot
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv .venv
source .venv/bin/activate        # Linux / macOS
.venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Get Binance Futures Testnet credentials

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Click **API Key** → **Generate HMAC\_SHA256 Key**
4. Copy the **API Key** and **Secret Key**

### 5. Set credentials (choose one way)

**Option A — environment variables (recommended)**

```bash
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"
```

**Option B — interactive prompt**

If the environment variables are absent, the bot will prompt you to enter
your credentials at runtime (secret is masked).

---

## How to Run

All commands are run from the `trading_bot/` directory:

```bash
cd trading_bot
python -m bot.cli <command> [options]
```

### Place a MARKET order

```bash
# Buy 0.001 BTC at market price
python -m bot.cli place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Sell 0.01 ETH at market price
python -m bot.cli place --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

### Place a LIMIT order

```bash
# Sell 0.001 BTC with a limit price of 97,500 USDT (GTC)
python -m bot.cli place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 97500

# Buy 0.01 ETH at 3,100 USDT, IOC
python -m bot.cli place --symbol ETHUSDT --side BUY --type LIMIT --quantity 0.01 --price 3100 --tif IOC
```

### Place a STOP\_MARKET order (bonus order type)

```bash
# Stop-market sell: triggers at 93,000 USDT
python -m bot.cli place --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 93000
```

### Place a STOP\_LIMIT order (bonus order type)

```bash
# Stop-limit buy: triggers at 3,050, limit at 3,100
python -m bot.cli place --symbol ETHUSDT --side BUY --type STOP_LIMIT --quantity 0.01 --price 3100 --stop-price 3050
```

### View account balance

```bash
python -m bot.cli balance
```

### List open orders

```bash
# All open orders
python -m bot.cli open-orders

# Filtered by symbol
python -m bot.cli open-orders --symbol BTCUSDT
```

### Cancel an order

```bash
python -m bot.cli cancel --symbol BTCUSDT --order-id 3821917853
```

---

## Sample Output

```
=======================================================
  ORDER REQUEST
=======================================================
  symbol=BTCUSDT  side=BUY  type=MARKET  qty=0.001
=======================================================

  ORDER RESPONSE
=======================================================
  orderId    : 3821904712
  clientOrderId: x-HEzFBgER8a4d2f01
  status     : FILLED
  executedQty: 0.001
  avgPrice   : 96241.30
  origQty    : 0.001
  type       : MARKET
  side       : BUY
  timeInForce: GTC
=======================================================
  ✔  ORDER PLACED SUCCESSFULLY
```

---

## Logging

Logs are written to `logs/trading_bot.log` (rotating, max 5 MB, 3 backups).

- **File**: DEBUG level and above — full API request params, raw responses, errors
- **Console**: INFO level and above — order summaries, success/failure messages

Sample log entries are included in `logs/trading_bot.log`.

---

## Assumptions

- All orders are placed against the USDT-M perpetual futures on the **testnet** only.
  The `BASE_URL` in `bot/client.py` is hardcoded to `https://testnet.binancefuture.com`.
- `timeInForce` defaults to `GTC` for LIMIT / STOP\_LIMIT orders; pass `--tif IOC` or
  `--tif FOK` to override.
- Quantity and price strings are passed as-is to the API to preserve decimal precision;
  validation ensures they are positive finite numbers.
- `positionSide` is left at the default (`BOTH`), assuming **One-Way Mode** on the
  testnet account. If your account uses Hedge Mode, add `--position-side LONG/SHORT`.
- No persistent state or database is used; each CLI invocation is stateless.

---

## Dependencies

| Package | Version | Purpose |
|---|---|---|
| requests | ≥ 2.31.0 | HTTP client for REST API calls |

Python 3.9+ required (uses `str | float` union types).

---

## Bonus

This bot implements **STOP\_LIMIT** and **STOP\_MARKET** as the bonus third order type,
covering both stop variants required for real trading workflows.
