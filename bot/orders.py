"""High-level order placement logic — sits between CLI and the raw client."""

from __future__ import annotations

from typing import Any, Dict, Optional

from .client import BinanceClient, BinanceAPIError
from .validators import validate_all, ValidationError
from .logging_config import get_logger

logger = get_logger("orders")


def _fmt_order_summary(params: dict) -> str:
    """Return a human-readable one-liner describing the order request."""
    parts = [
        f"symbol={params['symbol']}",
        f"side={params['side']}",
        f"type={params['order_type']}",
        f"qty={params['quantity']}",
    ]
    if "price" in params:
        parts.append(f"price={params['price']}")
    if "stop_price" in params:
        parts.append(f"stopPrice={params['stop_price']}")
    return "  ".join(parts)


def _fmt_order_response(resp: Dict[str, Any]) -> str:
    """Return a human-readable summary of the order response."""
    lines = [
        f"  orderId    : {resp.get('orderId', 'N/A')}",
        f"  clientOrderId: {resp.get('clientOrderId', 'N/A')}",
        f"  status     : {resp.get('status', 'N/A')}",
        f"  executedQty: {resp.get('executedQty', '0')}",
        f"  avgPrice   : {resp.get('avgPrice', 'N/A')}",
        f"  origQty    : {resp.get('origQty', 'N/A')}",
        f"  type       : {resp.get('type', 'N/A')}",
        f"  side       : {resp.get('side', 'N/A')}",
        f"  timeInForce: {resp.get('timeInForce', 'N/A')}",
    ]
    return "\n".join(lines)


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
    stop_price: Optional[str | float] = None,
    time_in_force: str = "GTC",
    reduce_only: bool = False,
) -> Dict[str, Any]:
    """
    Validate inputs, place the order, and return the API response.

    Raises
    ------
    ValidationError   : if any input parameter is invalid
    BinanceAPIError   : if the API rejects the order
    requests.exceptions.RequestException : on network failures
    """
    # --- Validate ---
    try:
        params = validate_all(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )
    except ValidationError as exc:
        logger.error("Validation failed: %s", exc)
        raise

    # --- Print & log request summary ---
    summary = _fmt_order_summary(params)
    logger.info("Order request: %s", summary)
    print(f"\n{'='*55}")
    print("  ORDER REQUEST")
    print(f"{'='*55}")
    print(f"  {summary}")
    print(f"{'='*55}")

    # --- Place ---
    try:
        response = client.place_order(
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params.get("price"),
            stop_price=params.get("stop_price"),
            time_in_force=time_in_force,
            reduce_only=reduce_only,
        )
    except BinanceAPIError as exc:
        logger.error("API error while placing order: %s", exc)
        print(f"\n  ✗  ORDER FAILED")
        print(f"     {exc}")
        raise
    except Exception as exc:
        logger.error("Unexpected error while placing order: %s", exc)
        print(f"\n  ✗  ORDER FAILED (unexpected error)")
        print(f"     {exc}")
        raise

    # --- Print & log response ---
    resp_text = _fmt_order_response(response)
    logger.info("Order response:\n%s", resp_text)
    print(f"\n  ORDER RESPONSE")
    print(f"{'='*55}")
    print(resp_text)
    print(f"{'='*55}")
    print(f"  ✔  ORDER PLACED SUCCESSFULLY\n")

    return response
