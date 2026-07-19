# Theta MCP server

An MCP server that exposes [ThetaData](https://www.thetadata.net/) equity and
option market data (historical bars, quotes, and greeks including theta decay)
as tools, so agents can pull market data while working in this repo.

It talks to a local **ThetaData Terminal** process (the desktop/CLI app
ThetaData provides, normally listening on `http://127.0.0.1:25510`) and never
reaches the network directly itself.

## Setup

1. Install dependencies:

   ```bash
   pip install -r theta_mcp/requirements.txt
   ```

2. Start the ThetaData Terminal application (see ThetaData's docs) and make
   sure it's reachable, by default at `http://127.0.0.1:25510`.

3. Start this MCP server (HTTP transport):

   ```bash
   python -m theta_mcp.server --port 8000
   ```

   Env vars work too: `THETA_MCP_HOST`, `THETA_MCP_PORT`, `THETA_TERMINAL_URL`.

4. Register it with Claude Code:

   ```bash
   claude mcp add theta --transport http http://127.0.0.1:8000/mcp
   ```

## Tools

- `list_expirations(root)` - available option expirations for a root symbol
- `list_strikes(root, expiration)` - available strikes for a root/expiration
- `get_stock_history_eod(root, start_date, end_date)` - historical daily OHLC bars
- `get_stock_quote_snapshot(root)` - latest quote snapshot
- `get_option_history_eod(root, expiration, strike, right, start_date, end_date)` - historical option OHLC bars
- `get_option_greeks_history(root, expiration, strike, right, start_date, end_date)` - historical greeks (delta, gamma, theta, vega, rho, IV)
- `get_option_greeks_snapshot(root, expiration, strike, right)` - latest greeks snapshot

Dates use `YYYYMMDD`. Strikes are dollar amounts (e.g. `150.0`); the client
converts them to ThetaData's tenths-of-a-cent integer encoding internally.
