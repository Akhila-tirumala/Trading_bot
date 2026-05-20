"""Input validation for order parameters."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET", "STOP_LIMIT"}


class ValidationError(ValueError):
    """Raised when user-supplied order parameters fail validation."""


def validate_symbol(symbol: str) -> str:
    """Return the symbol uppercased, or raise ValidationError."""
    if not symbol or not isinstance(symbol, str):
        raise ValidationError("Symbol must be a non-empty string (e.g. BTCUSDT).")
    symbol = symbol.strip().upper()
    if len(symbol) < 3:
        raise ValidationError(f"Symbol '{symbol}' looks too short. Expected e.g. BTCUSDT.")
    return symbol


def validate_side(side: str) -> str:
    """Return BUY or SELL, or raise ValidationError."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(
            f"Side must be one of {sorted(VALID_SIDES)}, got '{side}'."
        )
    return side


def validate_order_type(order_type: str) -> str:
    """Return the order type uppercased, or raise ValidationError."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'."
        )
    return order_type


def validate_quantity(quantity: str | float) -> str:
    """Return quantity as a string, ensuring it is a positive number."""
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValidationError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValidationError(f"Quantity must be greater than 0, got {qty}.")
    return str(qty)


def validate_price(price: Optional[str | float], order_type: str) -> Optional[str]:
    """
    Validate price field.
    - Required for LIMIT and STOP_LIMIT orders.
    - Must be positive if provided.
    """
    if order_type in {"LIMIT", "STOP_LIMIT"}:
        if price is None:
            raise ValidationError(f"Price is required for {order_type} orders.")
        try:
            p = Decimal(str(price))
        except InvalidOperation:
            raise ValidationError(f"Price '{price}' is not a valid number.")
        if p <= 0:
            raise ValidationError(f"Price must be greater than 0, got {p}.")
        return str(p)

    # MARKET / STOP_MARKET — price is ignored
    return None


def validate_stop_price(stop_price: Optional[str | float], order_type: str) -> Optional[str]:
    """Validate stop_price for STOP_MARKET / STOP_LIMIT orders."""
    if order_type in {"STOP_MARKET", "STOP_LIMIT"}:
        if stop_price is None:
            raise ValidationError(f"stop_price is required for {order_type} orders.")
        try:
            sp = Decimal(str(stop_price))
        except InvalidOperation:
            raise ValidationError(f"stop_price '{stop_price}' is not a valid number.")
        if sp <= 0:
            raise ValidationError(f"stop_price must be greater than 0, got {sp}.")
        return str(sp)
    return None


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
    stop_price: Optional[str | float] = None,
) -> dict:
    """
    Run all validations and return a cleaned parameters dict.
    Raises ValidationError on the first failure.
    """
    cleaned_symbol = validate_symbol(symbol)
    cleaned_side = validate_side(side)
    cleaned_type = validate_order_type(order_type)
    cleaned_qty = validate_quantity(quantity)
    cleaned_price = validate_price(price, cleaned_type)
    cleaned_stop = validate_stop_price(stop_price, cleaned_type)

    params: dict = {
        "symbol": cleaned_symbol,
        "side": cleaned_side,
        "order_type": cleaned_type,
        "quantity": cleaned_qty,
    }
    if cleaned_price is not None:
        params["price"] = cleaned_price
    if cleaned_stop is not None:
        params["stop_price"] = cleaned_stop

    return params
