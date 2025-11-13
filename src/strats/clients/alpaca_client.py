from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Literal

import requests

from strats.config import Settings, settings as global_settings
from strats.utils.logger import logger as default_logger


class AlpacaAPIError(RuntimeError):
    """Raised when Alpaca returns a non-2xx response."""

    def __init__(self, message: str, status_code: int, response_body: Any) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.response_body = response_body


class AlpacaClient:
    """
    Thin HTTP client for Alpaca Trading API v2.

    Responsibilities:
    - Handle authentication (headers)
    - Provide small, focused methods for trading-related operations
    - Normalize errors into AlpacaAPIError
    """

    def __init__(
        self,
        settings: Optional[Settings] = None,
        logger: Optional[logging.Logger] = None,
        timeout_seconds: float = 10.0,
    ) -> None:
        # Allow dependency injection for tests, but default to global config.
        self._settings: Settings = settings or global_settings
        self._logger: logging.Logger = logger or default_logger
        self._timeout = timeout_seconds

        # Normalize base URL: e.g. "https://paper-api.alpaca.markets"
        self._base_url = self._settings.ALPACA_BASE_URL.rstrip("/")

        # Re-use HTTP session for efficiency
        self._session = requests.Session()
        self._session.headers.update(
            {
                "APCA-API-KEY-ID": self._settings.ALPACA_API_KEY,
                "APCA-API-SECRET-KEY": self._settings.ALPACA_SECRET_KEY,
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
        )

        self._logger.info(
            "Initialized AlpacaClient with base_url=%s", self._base_url
        )

    # -------------------------------------------------------------------------
    # Internal HTTP helper
    # -------------------------------------------------------------------------

    def _request(
        self,
        method: Literal["GET", "POST", "DELETE"],
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """Perform an HTTP request to Alpaca and handle errors consistently."""
        if not path.startswith("/"):
            path = "/" + path

        url = f"{self._base_url}{path}"

        self._logger.debug(
            "Alpaca request: method=%s url=%s params=%s json=%s",
            method,
            url,
            params,
            json,
        )

        try:
            response = self._session.request(
                method=method,
                url=url,
                params=params,
                json=json,
                timeout=self._timeout,
            )
        except requests.RequestException as exc:
            msg = f"Error communicating with Alpaca: {exc!r}"
            self._logger.error(msg)
            raise AlpacaAPIError(msg, status_code=-1, response_body=None) from exc

        # Try to parse JSON (even for error bodies)
        try:
            body = response.json()
        except ValueError:
            body = response.text

        if not response.ok:
            msg = (
                f"Alpaca API error {response.status_code} for {method} {url}: {body}"
            )
            self._logger.error(msg)
            raise AlpacaAPIError(msg, status_code=response.status_code, response_body=body)

        self._logger.debug(
            "Alpaca response %s %s: %s", method, url, body
        )
        return body

    # -------------------------------------------------------------------------
    # Public API methods
    # -------------------------------------------------------------------------

    def get_account(self) -> Dict[str, Any]:
        """
        Fetch account information.

        GET /v2/account
        """
        self._logger.info("Fetching Alpaca account information")
        return self._request("GET", "/v2/account")

    def get_positions(self, symbol: Optional[str] = None) -> Any:
        """
        Fetch open positions.

        - GET /v2/positions           → list of all positions
        - GET /v2/positions/{symbol}  → single position

        Returns:
            - list[dict] if symbol is None
            - dict if symbol is provided
        """
        if symbol:
            self._logger.info("Fetching Alpaca position for symbol=%s", symbol)
            path = f"/v2/positions/{symbol}"
        else:
            self._logger.info("Fetching all Alpaca positions")
            path = "/v2/positions"

        return self._request("GET", path)

    def submit_market_order(
        self,
        symbol: str,
        qty: int,
        side: Literal["buy", "sell"],
        time_in_force: Literal["day", "gtc", "opg", "cls", "ioc", "fok"] = "day",
        extra_fields: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Submit a simple market order.

        POST /v2/orders

        Docs (trading): POST /v2/orders with JSON like:
        {
          "symbol": "AAPL",
          "qty": "1",
          "side": "buy",
          "type": "market",
          "time_in_force": "day"
        }

        We keep this intentionally simple for your hourly/daily strategies.
        """

        if qty <= 0:
            raise ValueError(f"qty must be positive, got {qty}")

        payload: Dict[str, Any] = {
            "symbol": symbol,
            "qty": str(qty),  # API examples use string; JSON numeric also works, but string is safe.
            "side": side,
            "type": "market",
            "time_in_force": time_in_force,
        }

        if extra_fields:
            # Allow advanced usage (notional, extended hours flags, etc.)
            payload.update(extra_fields)

        self._logger.info(
            "Submitting Alpaca market order: side=%s symbol=%s qty=%s tif=%s",
            side,
            symbol,
            qty,
            time_in_force,
        )

        return self._request("POST", "/v2/orders", json=payload)

    def cancel_all_orders(self) -> List[Dict[str, Any]]:
        """
        Cancel all open orders.

        DELETE /v2/orders
        """
        self._logger.info("Cancelling all Alpaca open orders")
        return self._request("DELETE", "/v2/orders")
