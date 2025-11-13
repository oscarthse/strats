from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, Mapping, Sequence, Optional

from strats.config import Settings, settings as global_settings
from strats.utils.logger import logger


Action = Literal["BUY", "SELL", "HOLD"]


@dataclass
class TradeDecision:
    """
    Simple, structured representation of what the strategy wants to do.

    This is the "contract" between the strategy layer and the trading layer.
    """
    action: Action
    symbol: str
    qty: int
    last_price: float
    threshold: float
    reason: str


def _extract_last_price(quotes: Any) -> float:
    """
    Best-effort extraction of the most recent price from the quotes object
    returned by the DataClient / Enode SDK.

    This is intentionally defensive:
    - Supports pandas DataFrame with a 'price' or 'close' column
    - Supports list[dict] with 'price' or 'close' keys
    - Raises ValueError if it can't find a reasonable field
    """
    # Case 1: pandas DataFrame-like (has .iloc and .columns)
    if hasattr(quotes, "iloc") and hasattr(quotes, "columns"):
        cols = list(quotes.columns)

        price_col_candidates = ["price", "last", "close", "mid"]
        for col in price_col_candidates:
            if col in cols:
                if len(quotes) == 0:
                    raise ValueError("Quotes DataFrame is empty; cannot extract last price.")
                last_price = float(quotes[col].iloc[-1])
                logger.debug("Extracted last price from DataFrame column %s: %s", col, last_price)
                return last_price

        raise ValueError(
            f"Could not find price-like column in quotes DataFrame. Columns: {cols}"
        )

    # Case 2: list of dicts (e.g. SDK returning raw rows)
    if isinstance(quotes, Sequence) and not isinstance(quotes, (str, bytes)):
        if len(quotes) == 0:
            raise ValueError("Quotes sequence is empty; cannot extract last price.")

        last_item = quotes[-1]
        if isinstance(last_item, Mapping):
            for key in ("price", "last", "close", "mid"):
                if key in last_item:
                    last_price = float(last_item[key])
                    logger.debug("Extracted last price from list[dict] key %s: %s", key, last_price)
                    return last_price

        raise ValueError(
            "Quotes sequence does not contain a dict with a recognizable price key "
            "(expected one of 'price', 'last', 'close', 'mid')."
        )

    # If we get here, we don't know how to handle the structure
    raise ValueError(
        f"Unsupported quotes type for price extraction: {type(quotes).__name__}"
    )


def run_dummy_strategy(
    symbol: str,
    quotes: Any,
    *,
    threshold: float,
    settings: Optional[Settings] = None,
) -> TradeDecision:
    """
    The simplest possible strategy:

    - Take some quotes data (from DataClient / Enode SDK).
    - Extract the most recent price.
    - If price > threshold  → SELL
    - If price < threshold  → BUY
    - If price == threshold → HOLD

    Args:
        symbol:
            The symbol this strategy is evaluating (e.g. "AAPL").
        quotes:
            Market data object obtained via DataClient. Can be:
            - pandas DataFrame with a 'price'/'close' column, OR
            - list[dict] with a 'price'/'close' key, etc.
        threshold:
            The reference price "X" from your description.
            For example: a fixed level you configure per symbol.
        settings:
            Optional Settings object. If not provided, the global settings
            instance is used. We use this to obtain ORDER_QTY.

    Returns:
        TradeDecision: a BUY/SELL/HOLD decision with metadata.
    """
    cfg = settings or global_settings

    last_price = _extract_last_price(quotes)
    qty = cfg.ORDER_QTY

    logger.info(
        "Running dummy strategy for symbol=%s with last_price=%.4f, threshold=%.4f, qty=%s",
        symbol,
        last_price,
        threshold,
        qty,
    )

    # Decide action
    if last_price > threshold:
        action: Action = "SELL"
        reason = f"last_price ({last_price:.4f}) is ABOVE threshold ({threshold:.4f})"
    elif last_price < threshold:
        action = "BUY"
        reason = f"last_price ({last_price:.4f}) is BELOW threshold ({threshold:.4f})"
    else:
        action = "HOLD"
        reason = f"last_price ({last_price:.4f}) is EQUAL to threshold ({threshold:.4f})"

    decision = TradeDecision(
        action=action,
        symbol=symbol,
        qty=qty,
        last_price=last_price,
        threshold=threshold,
        reason=reason,
    )

    logger.info(
        "Strategy decision for %s: action=%s qty=%s reason=%s",
        symbol,
        decision.action,
        decision.qty,
        decision.reason,
    )

    return decision
