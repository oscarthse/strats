from __future__ import annotations

import os
import logging
from typing import Any, Optional

from strats.config import Settings, settings as global_settings

# Set env vars BEFORE importing enode_quant (SDK caches credentials at import time)
os.environ.setdefault("ENODE_API_URL", global_settings.ENODE_API_URL)
os.environ.setdefault("ENODE_API_KEY", global_settings.ENODE_API_KEY)

from enode_quant import (
    get_stock_quotes as sdk_get_stock_quotes,
    get_stock_candles as sdk_get_stock_candles,
    get_option_contracts as sdk_get_option_contracts,
    get_option_quotes as sdk_get_option_quotes,
)
from strats.utils.logger import logger as default_logger


class DataClientError(RuntimeError):
    """Raised when there is an error fetching data from the Enode data platform."""


class DataClient:
    """
    Thin wrapper around the Enode Quant SDK.

    Responsibilities:
    - Provide a stable, well-logged interface for the strategy layer.
    - Catch and wrap SDK errors into DataClientError.
    - Keep all data access logic in one place.
    """

    def __init__(
        self,
        settings: Optional[Settings] = None,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        self._settings: Settings = settings or global_settings
        self._logger: logging.Logger = logger or default_logger
        self._logger.info("Initialized DataClient using Enode Quant SDK")
    # -------------------------------------------------------------------------
    # STOCK DATA
    # -------------------------------------------------------------------------

    def get_stock_quotes(self, symbol: str, **kwargs: Any) -> Any:
        """
        Get stock quotes for a single symbol.

        This is a thin pass-through to enode_quant.get_stock_quotes.

        Args:
            symbol: Ticker symbol, e.g. "AAPL".
            **kwargs: Forwarded to the underlying SDK. For example,
                      your SDK might support parameters like:
                      - as_dataframe=True
                      - start, end, limit, etc.

        Returns:
            Whatever type the SDK returns (e.g. list[dict] or DataFrame).

        Raises:
            DataClientError: If the underlying SDK call fails.
        """
        self._logger.info("Fetching stock quotes for symbol=%s", symbol)
        try:
            result = sdk_get_stock_quotes(symbol, **kwargs)
            self._logger.debug("Received stock quotes for %s: %s", symbol, result)
            return result
        except Exception as exc:
            msg = f"Failed to fetch stock quotes for symbol={symbol!r}: {exc!r}"
            self._logger.error(msg)
            raise DataClientError(msg) from exc

    def get_stock_candles(self, symbol: str, **kwargs: Any) -> Any:
        """
        Get stock candles for a single symbol.

        Thin pass-through to enode_quant.get_stock_candles.

        Args:
            symbol: Ticker symbol, e.g. "AAPL".
            **kwargs: Forwarded to the underlying SDK (e.g. timeframe, start, end,
                      as_dataframe=True, etc.).

        Returns:
            SDK result (e.g. list[dict] or DataFrame).

        Raises:
            DataClientError: If the SDK call fails.
        """
        self._logger.info("Fetching stock candles for symbol=%s", symbol)
        try:
            result = sdk_get_stock_candles(symbol, **kwargs)
            self._logger.debug("Received stock candles for %s: %s", symbol, result)
            return result
        except Exception as exc:
            msg = f"Failed to fetch stock candles for symbol={symbol!r}: {exc!r}"
            self._logger.error(msg)
            raise DataClientError(msg) from exc

    # -------------------------------------------------------------------------
    # OPTIONS DATA
    # -------------------------------------------------------------------------

    def get_option_contracts(self, symbol: str, **kwargs: Any) -> Any:
        """
        Get option contracts for a given underlying symbol.

        Thin pass-through to enode_quant.get_option_contracts.

        Args:
            symbol: Underlying symbol, e.g. "AAPL".
            **kwargs: Forwarded to SDK (e.g. option_type="call", expiry filters,
                      as_dataframe=True, etc.).

        Returns:
            SDK result (e.g. list[dict] or DataFrame).

        Raises:
            DataClientError: If the SDK call fails.
        """
        self._logger.info("Fetching option contracts for symbol=%s", symbol)
        try:
            result = sdk_get_option_contracts(symbol, **kwargs)
            self._logger.debug(
                "Received option contracts for %s: %s", symbol, result
            )
            return result
        except Exception as exc:
            msg = f"Failed to fetch option contracts for symbol={symbol!r}: {exc!r}"
            self._logger.error(msg)
            raise DataClientError(msg) from exc

    def get_option_quotes(self, symbol: str, **kwargs: Any) -> Any:
        """
        Get option quotes for a given underlying or specific contract,
        depending on how your SDK defines it.

        Thin pass-through to enode_quant.get_option_quotes.

        Args:
            symbol: Underlying or contract symbol, depending on SDK semantics.
            **kwargs: Forwarded to SDK (e.g. contract filters, as_dataframe=True, etc.).

        Returns:
            SDK result.

        Raises:
            DataClientError: If the SDK call fails.
        """
        self._logger.info("Fetching option quotes for symbol=%s", symbol)
        try:
            result = sdk_get_option_quotes(symbol, **kwargs)
            self._logger.debug("Received option quotes for %s: %s", symbol, result)
            return result
        except Exception as exc:
            msg = f"Failed to fetch option quotes for symbol={symbol!r}: {exc!r}"
            self._logger.error(msg)
            raise DataClientError(msg) from exc
