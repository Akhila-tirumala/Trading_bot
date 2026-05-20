"""Binance Futures Testnet REST client (USDT-M)."""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from .logging_config import get_logger

logger = get_logger("client")

BASE_URL = "https://testnet.binancefuture.com"
RECV_WINDOW = 5000  # ms


class BinanceAPIError(Exception):
    """Raised when the Binance API returns a non-2xx response or error payload."""

    def __init__(self, status_code: int, code: int, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"BinanceAPIError [{status_code}] code={code}: {message}")


class BinanceClient:
    """Thin wrapper around the Binance Futures Testnet REST API."""

    def __init__(self, api_key: str, api_secret: str, base_url: str = BASE_URL):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug("BinanceClient initialised (base_url=%s)", self.base_url)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Append a HMAC-SHA256 signature to params dict."""
        query = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _handle_response(self, response: requests.Response) -> Dict[str, Any]:
        """Parse response JSON; raise BinanceAPIError on failure."""
        try:
            data = response.json()
        except ValueError:
            response.raise_for_status()
            raise

        logger.debug("API response [%s]: %s", response.status_code, data)

        if not response.ok:
            code = data.get("code", response.status_code)
            msg = data.get("msg", response.text)
            raise BinanceAPIError(response.status_code, code, msg)

        # Some endpoints return a list (e.g. open orders)
        if isinstance(data, list):
            return {"data": data}

        if "code" in data and data["code"] != 200:
            raise BinanceAPIError(response.status_code, data["code"], data.get("msg", ""))

        return data

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_server_time(self) -> int:
        """Fetch server time (ms since epoch) — useful for clock sync checks."""
        url = f"{self.base_url}/fapi/v1/time"
        logger.debug("GET %s", url)
        resp = self.session.get(url, timeout=10)
        data = self._handle_response(resp)
        return data["serverTime"]

    def get_exchange_info(self) -> Dict[str, Any]:
        """Return exchange metadata including symbol specs."""
        url = f"{self.base_url}/fapi/v1/exchangeInfo"
        logger.debug("GET %s", url)
        resp = self.session.get(url, timeout=10)
        return self._handle_response(resp)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str,
        price: Optional[str] = None,
        stop_price: Optional[str] = None,
        time_in_force: str = "GTC",
        reduce_only: bool = False,
    ) -> Dict[str, Any]:
        """
        Place a new futures order.

        Parameters
        ----------
        symbol        : e.g. 'BTCUSDT'
        side          : 'BUY' or 'SELL'
        order_type    : 'MARKET', 'LIMIT', 'STOP_MARKET', 'STOP_LIMIT'
        quantity      : order size (string to preserve precision)
        price         : limit price (required for LIMIT / STOP_LIMIT)
        stop_price    : trigger price (required for STOP_MARKET / STOP_LIMIT)
        time_in_force : 'GTC', 'IOC', 'FOK' (ignored for MARKET)
        reduce_only   : if True, order may only reduce an existing position
        """
        url = f"{self.base_url}/fapi/v1/order"

        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
            "recvWindow": RECV_WINDOW,
            "timestamp": self._timestamp(),
        }

        if order_type in {"LIMIT", "STOP_LIMIT"}:
            params["timeInForce"] = time_in_force
            params["price"] = price

        if order_type in {"STOP_MARKET", "STOP_LIMIT"}:
            params["stopPrice"] = stop_price

        if reduce_only:
            params["reduceOnly"] = "true"

        self._sign(params)

        logger.info(
            "Placing order: symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
            symbol,
            side,
            order_type,
            quantity,
            price,
            stop_price,
        )
        logger.debug("POST %s params=%s", url, {k: v for k, v in params.items() if k != "signature"})

        resp = self.session.post(url, data=params, timeout=15)
        result = self._handle_response(resp)

        logger.info(
            "Order placed successfully: orderId=%s status=%s executedQty=%s avgPrice=%s",
            result.get("orderId"),
            result.get("status"),
            result.get("executedQty"),
            result.get("avgPrice"),
        )
        return result

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel an open order by orderId."""
        url = f"{self.base_url}/fapi/v1/order"
        params = {
            "symbol": symbol,
            "orderId": order_id,
            "recvWindow": RECV_WINDOW,
            "timestamp": self._timestamp(),
        }
        self._sign(params)
        logger.info("Cancelling order: symbol=%s orderId=%s", symbol, order_id)
        resp = self.session.delete(url, params=params, timeout=10)
        return self._handle_response(resp)

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        """Return a list of open orders, optionally filtered by symbol."""
        url = f"{self.base_url}/fapi/v1/openOrders"
        params: Dict[str, Any] = {
            "recvWindow": RECV_WINDOW,
            "timestamp": self._timestamp(),
        }
        if symbol:
            params["symbol"] = symbol
        self._sign(params)
        logger.debug("Fetching open orders (symbol=%s)", symbol)
        resp = self.session.get(url, params=params, timeout=10)
        data = self._handle_response(resp)
        return data.get("data", data) if isinstance(data, dict) else data

    def get_account_balance(self) -> list:
        """Return futures account balance list."""
        url = f"{self.base_url}/fapi/v2/balance"
        params: Dict[str, Any] = {
            "recvWindow": RECV_WINDOW,
            "timestamp": self._timestamp(),
        }
        self._sign(params)
        logger.debug("Fetching account balance")
        resp = self.session.get(url, params=params, timeout=10)
        data = self._handle_response(resp)
        return data.get("data", data) if isinstance(data, dict) else data
