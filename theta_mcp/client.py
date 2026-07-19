# theta_mcp/client.py
"""Thin HTTP client for the local ThetaData Terminal REST API (v2).

The ThetaData Terminal is a local process (typically listening on
http://127.0.0.1:25510) that proxies requests to ThetaData's market data
service. This client only talks to that local process - it never reaches
the network directly.
"""

from __future__ import annotations

import os
from typing import Any

import requests

DEFAULT_TERMINAL_URL = "http://127.0.0.1:25510"
DEFAULT_TIMEOUT_SECONDS = 30


class ThetaDataError(RuntimeError):
    """Raised when the ThetaData Terminal request fails or returns an error."""


class ThetaDataClient:
    def __init__(self, base_url: str | None = None, timeout: float = DEFAULT_TIMEOUT_SECONDS):
        self.base_url = (base_url or os.environ.get("THETA_TERMINAL_URL") or DEFAULT_TERMINAL_URL).rstrip("/")
        self.timeout = timeout

    def _get(self, path: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        params = {k: v for k, v in params.items() if v is not None}
        url = f"{self.base_url}{path}"
        try:
            resp = requests.get(url, params=params, timeout=self.timeout)
        except requests.exceptions.ConnectionError as e:
            raise ThetaDataError(
                f"Could not reach ThetaData Terminal at {self.base_url}. "
                "Make sure the Terminal application is running locally."
            ) from e
        except requests.exceptions.Timeout as e:
            raise ThetaDataError(f"Request to ThetaData Terminal timed out after {self.timeout}s.") from e

        if resp.status_code != 200:
            raise ThetaDataError(f"ThetaData Terminal returned HTTP {resp.status_code} for {url}: {resp.text[:500]}")

        payload = resp.json()
        header = payload.get("header", {})
        if header.get("error_type") not in (None, "null"):
            raise ThetaDataError(f"ThetaData Terminal error: {header.get('error_type')} - {header.get('error_msg')}")

        columns = header.get("format", [])
        rows = payload.get("response", [])
        if not columns:
            return rows
        return [dict(zip(columns, row)) for row in rows]

    @staticmethod
    def _strike_to_ticks(strike: float) -> int:
        """ThetaData encodes strikes as integer tenths-of-a-cent (dollars * 1000)."""
        return int(round(float(strike) * 1000))

    # ---- Reference / listing endpoints ----

    def list_expirations(self, root: str) -> list[dict[str, Any]]:
        return self._get("/v2/list/expirations", {"root": root})

    def list_strikes(self, root: str, expiration: str) -> list[dict[str, Any]]:
        return self._get("/v2/list/strikes", {"root": root, "exp": expiration})

    # ---- Stock endpoints ----

    def get_stock_history_eod(self, root: str, start_date: str, end_date: str) -> list[dict[str, Any]]:
        return self._get(
            "/v2/hist/stock/eod",
            {"root": root, "start_date": start_date, "end_date": end_date},
        )

    def get_stock_quote_snapshot(self, root: str) -> list[dict[str, Any]]:
        return self._get("/v2/snapshot/stock/quote", {"root": root})

    # ---- Option endpoints ----

    def get_option_history_eod(
        self,
        root: str,
        expiration: str,
        strike: float,
        right: str,
        start_date: str,
        end_date: str,
    ) -> list[dict[str, Any]]:
        return self._get(
            "/v2/hist/option/eod",
            {
                "root": root,
                "exp": expiration,
                "strike": self._strike_to_ticks(strike),
                "right": right.upper(),
                "start_date": start_date,
                "end_date": end_date,
            },
        )

    def get_option_greeks_history(
        self,
        root: str,
        expiration: str,
        strike: float,
        right: str,
        start_date: str,
        end_date: str,
    ) -> list[dict[str, Any]]:
        """Historical greeks (delta, gamma, theta, vega, rho, implied volatility)."""
        return self._get(
            "/v2/hist/option/greeks",
            {
                "root": root,
                "exp": expiration,
                "strike": self._strike_to_ticks(strike),
                "right": right.upper(),
                "start_date": start_date,
                "end_date": end_date,
            },
        )

    def get_option_greeks_snapshot(
        self,
        root: str,
        expiration: str,
        strike: float,
        right: str,
    ) -> list[dict[str, Any]]:
        return self._get(
            "/v2/snapshot/option/greeks",
            {
                "root": root,
                "exp": expiration,
                "strike": self._strike_to_ticks(strike),
                "right": right.upper(),
            },
        )
