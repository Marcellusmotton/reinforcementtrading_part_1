# theta_mcp/server.py
"""MCP server exposing ThetaData market data as tools, served over HTTP transport.

Run it, then register it with Claude Code:

    python -m theta_mcp.server --port 8000
    claude mcp add theta --transport http http://127.0.0.1:8000/mcp

Configuration (env vars, overridden by CLI flags):
    THETA_TERMINAL_URL  Base URL of the local ThetaData Terminal (default http://127.0.0.1:25510)
    THETA_MCP_HOST      Host this MCP server binds to (default 127.0.0.1)
    THETA_MCP_PORT      Port this MCP server binds to (default 8000)
"""

from __future__ import annotations

import argparse
import os

from mcp.server.fastmcp import FastMCP

from theta_mcp.client import ThetaDataClient, ThetaDataError

mcp = FastMCP(
    "theta",
    instructions="Query historical and real-time equity/option market data via a local ThetaData Terminal.",
    host=os.environ.get("THETA_MCP_HOST", "127.0.0.1"),
    port=int(os.environ.get("THETA_MCP_PORT", "8000")),
)

client = ThetaDataClient()


def _call(fn, /, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ThetaDataError as e:
        return {"error": str(e)}


@mcp.tool()
def list_expirations(root: str) -> list[dict] | dict:
    """List available option expiration dates for an underlying root symbol."""
    return _call(client.list_expirations, root)


@mcp.tool()
def list_strikes(root: str, expiration: str) -> list[dict] | dict:
    """List available option strikes for a root symbol and expiration (YYYYMMDD)."""
    return _call(client.list_strikes, root, expiration)


@mcp.tool()
def get_stock_history_eod(root: str, start_date: str, end_date: str) -> list[dict] | dict:
    """Historical end-of-day OHLC bars for a stock. Dates are YYYYMMDD."""
    return _call(client.get_stock_history_eod, root, start_date, end_date)


@mcp.tool()
def get_stock_quote_snapshot(root: str) -> list[dict] | dict:
    """Latest real-time quote snapshot for a stock."""
    return _call(client.get_stock_quote_snapshot, root)


@mcp.tool()
def get_option_history_eod(
    root: str, expiration: str, strike: float, right: str, start_date: str, end_date: str
) -> list[dict] | dict:
    """Historical end-of-day OHLC bars for an option contract.

    expiration/dates are YYYYMMDD, strike is the dollar strike price (e.g. 150.0), right is "C" or "P".
    """
    return _call(client.get_option_history_eod, root, expiration, strike, right, start_date, end_date)


@mcp.tool()
def get_option_greeks_history(
    root: str, expiration: str, strike: float, right: str, start_date: str, end_date: str
) -> list[dict] | dict:
    """Historical option greeks (delta, gamma, theta, vega, rho, implied volatility).

    expiration/dates are YYYYMMDD, strike is the dollar strike price (e.g. 150.0), right is "C" or "P".
    """
    return _call(client.get_option_greeks_history, root, expiration, strike, right, start_date, end_date)


@mcp.tool()
def get_option_greeks_snapshot(root: str, expiration: str, strike: float, right: str) -> list[dict] | dict:
    """Latest real-time greeks snapshot for an option contract (delta, gamma, theta, vega, rho, IV)."""
    return _call(client.get_option_greeks_snapshot, root, expiration, strike, right)


def main() -> None:
    parser = argparse.ArgumentParser(description="Theta MCP server (HTTP transport)")
    parser.add_argument("--host", default=None, help="Host to bind (default: env THETA_MCP_HOST or 127.0.0.1)")
    parser.add_argument("--port", type=int, default=None, help="Port to bind (default: env THETA_MCP_PORT or 8000)")
    parser.add_argument(
        "--terminal-url",
        default=None,
        help="Base URL of the local ThetaData Terminal (default: env THETA_TERMINAL_URL or http://127.0.0.1:25510)",
    )
    args = parser.parse_args()

    if args.host:
        mcp.settings.host = args.host
    if args.port:
        mcp.settings.port = args.port
    if args.terminal_url:
        client.base_url = args.terminal_url.rstrip("/")

    mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()
