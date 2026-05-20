"""
CLI entry point for the Binance Futures Testnet Trading Bot.

Usage examples:
  python -m bot.cli place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
  python -m bot.cli place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000
  python -m bot.cli place --symbol ETHUSDT --side BUY --type STOP_LIMIT --quantity 0.01 --price 3100 --stop-price 3050
  python -m bot.cli balance
  python -m bot.cli open-orders --symbol BTCUSDT
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import requests

from .client import BinanceClient, BinanceAPIError
from .logging_config import setup_logging, get_logger
from .orders import place_order
from .validators import ValidationError

# ── Logger (set up before first use) ──────────────────────────────────────────
setup_logging("DEBUG")
logger = get_logger("cli")


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_credentials() -> tuple[str, str]:
    """
    Resolve API key & secret.  Priority:
      1. Environment variables  BINANCE_API_KEY / BINANCE_API_SECRET
      2. Prompt the user interactively (never stored)
    """
    api_key = os.environ.get("BINANCE_API_KEY", "").strip()
    api_secret = os.environ.get("BINANCE_API_SECRET", "").strip()

    if not api_key:
        api_key = input("Enter Binance Testnet API Key   : ").strip()
    if not api_secret:
        import getpass
        api_secret = getpass.getpass("Enter Binance Testnet API Secret: ").strip()

    if not api_key or not api_secret:
        print("ERROR: API credentials cannot be empty.", file=sys.stderr)
        sys.exit(1)

    return api_key, api_secret


def _make_client() -> BinanceClient:
    api_key, api_secret = _get_credentials()
    return BinanceClient(api_key=api_key, api_secret=api_secret)


# ── Sub-command handlers ───────────────────────────────────────────────────────

def cmd_place(args: argparse.Namespace) -> None:
    """Handle the 'place' sub-command."""
    client = _make_client()
    try:
        place_order(
            client=client,
            symbol=args.symbol,
            side=args.side.upper(),
            order_type=args.type.upper(),
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
            time_in_force=args.tif,
            reduce_only=args.reduce_only,
        )
    except (ValidationError, BinanceAPIError) as exc:
        logger.error("%s", exc)
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        print("\n  ✗  Network error: could not reach Binance Testnet.", file=sys.stderr)
        logger.error("Network error: ConnectionError")
        sys.exit(2)
    except requests.exceptions.Timeout:
        print("\n  ✗  Network error: request timed out.", file=sys.stderr)
        logger.error("Network error: Timeout")
        sys.exit(2)


def cmd_balance(args: argparse.Namespace) -> None:
    """Handle the 'balance' sub-command."""
    client = _make_client()
    try:
        balances = client.get_account_balance()
        print(f"\n{'='*55}")
        print("  ACCOUNT BALANCE")
        print(f"{'='*55}")
        non_zero = [b for b in balances if float(b.get("balance", 0)) != 0]
        if not non_zero:
            print("  (no non-zero balances)")
        for b in non_zero:
            print(
                f"  {b.get('asset', '?'):<10} balance={b.get('balance', '?')}  "
                f"availableBalance={b.get('availableBalance', '?')}"
            )
        print(f"{'='*55}\n")
    except BinanceAPIError as exc:
        print(f"\n  ✗  {exc}", file=sys.stderr)
        logger.error("%s", exc)
        sys.exit(1)


def cmd_open_orders(args: argparse.Namespace) -> None:
    """Handle the 'open-orders' sub-command."""
    client = _make_client()
    try:
        orders = client.get_open_orders(symbol=args.symbol)
        print(f"\n{'='*55}")
        print(f"  OPEN ORDERS{' for ' + args.symbol if args.symbol else ''}")
        print(f"{'='*55}")
        if not orders:
            print("  (no open orders)")
        for o in orders:
            print(
                f"  orderId={o.get('orderId')}  {o.get('symbol')}  "
                f"{o.get('side')} {o.get('type')}  "
                f"qty={o.get('origQty')}  price={o.get('price')}  "
                f"status={o.get('status')}"
            )
        print(f"{'='*55}\n")
    except BinanceAPIError as exc:
        print(f"\n  ✗  {exc}", file=sys.stderr)
        logger.error("%s", exc)
        sys.exit(1)


def cmd_cancel(args: argparse.Namespace) -> None:
    """Handle the 'cancel' sub-command."""
    client = _make_client()
    try:
        result = client.cancel_order(symbol=args.symbol.upper(), order_id=args.order_id)
        print(f"\n  ✔  Order {result.get('orderId')} cancelled (status={result.get('status')})\n")
        logger.info("Order cancelled: %s", result)
    except BinanceAPIError as exc:
        print(f"\n  ✗  {exc}", file=sys.stderr)
        logger.error("%s", exc)
        sys.exit(1)


# ── Argument parser ────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Binance Futures Testnet Trading Bot (USDT-M)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Market buy
  python -m bot.cli place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Limit sell
  python -m bot.cli place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 95000

  # Stop-limit buy
  python -m bot.cli place --symbol ETHUSDT --side BUY --type STOP_LIMIT --quantity 0.01 --price 3100 --stop-price 3050

  # Show balance
  python -m bot.cli balance

  # List open orders
  python -m bot.cli open-orders --symbol BTCUSDT

  # Cancel an order
  python -m bot.cli cancel --symbol BTCUSDT --order-id 123456
""",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    # ── place ──────────────────────────────────────────────────
    p_place = sub.add_parser("place", help="Place a new order")
    p_place.add_argument("--symbol",  required=True, help="Trading pair, e.g. BTCUSDT")
    p_place.add_argument("--side",    required=True, choices=["BUY", "SELL", "buy", "sell"],
                         help="Order side: BUY or SELL")
    p_place.add_argument("--type",    required=True,
                         choices=["MARKET", "LIMIT", "STOP_MARKET", "STOP_LIMIT",
                                  "market", "limit", "stop_market", "stop_limit"],
                         help="Order type")
    p_place.add_argument("--quantity", required=True, type=str,
                         help="Order quantity (e.g. 0.001)")
    p_place.add_argument("--price", default=None, type=str,
                         help="Limit price (required for LIMIT / STOP_LIMIT)")
    p_place.add_argument("--stop-price", dest="stop_price", default=None, type=str,
                         help="Stop trigger price (required for STOP_MARKET / STOP_LIMIT)")
    p_place.add_argument("--tif", default="GTC", choices=["GTC", "IOC", "FOK"],
                         help="Time-in-force (default: GTC)")
    p_place.add_argument("--reduce-only", dest="reduce_only", action="store_true",
                         help="Reduce-only order flag")
    p_place.set_defaults(func=cmd_place)

    # ── balance ────────────────────────────────────────────────
    p_bal = sub.add_parser("balance", help="Show account balance")
    p_bal.set_defaults(func=cmd_balance)

    # ── open-orders ────────────────────────────────────────────
    p_oo = sub.add_parser("open-orders", help="List open orders")
    p_oo.add_argument("--symbol", default=None, help="Filter by symbol (optional)")
    p_oo.set_defaults(func=cmd_open_orders)

    # ── cancel ─────────────────────────────────────────────────
    p_cancel = sub.add_parser("cancel", help="Cancel an open order")
    p_cancel.add_argument("--symbol",   required=True, help="Symbol, e.g. BTCUSDT")
    p_cancel.add_argument("--order-id", dest="order_id", required=True, type=int,
                          help="orderId to cancel")
    p_cancel.set_defaults(func=cmd_cancel)

    return parser


# ── Entry point ────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    logger.info("Command invoked: %s", args.command)
    args.func(args)


if __name__ == "__main__":
    main()
