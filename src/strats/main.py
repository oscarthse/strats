from __future__ import annotations

import os
from typing import Optional

from strats.config import Settings, settings
from strats.utils.logger import logger
from strats.clients.data_client import DataClient, DataClientError
from strats.clients.alpaca_client import AlpacaClient, AlpacaAPIError
from strats.strategy.dummy_strategy import TradeDecision, run_dummy_strategy


# ---------------------------------------------------------------------------
# Helper functions for env-driven strategy configuration
# ---------------------------------------------------------------------------


def _get_env_bool(name: str, default: bool) -> bool:
    """
    Read a boolean-like environment variable.

    Accepted truthy:  "1", "true", "yes", "y", "on"  (case-insensitive)
    Accepted falsy:   "0", "false", "no", "n", "off"

    Raises:
        RuntimeError if the value is not recognized.
    """
    raw = os.environ.get(name)
    if raw is None:
        return default

    value = raw.strip().lower()
    if value in ("1", "true", "yes", "y", "on"):
        return True
    if value in ("0", "false", "no", "n", "off"):
        return False

    raise RuntimeError(
        f"Invalid value for {name}={raw!r}. "
        "Expected one of: 1,0,true,false,yes,no,y,n,on,off (case-insensitive)."
    )


def _get_strategy_threshold() -> float:
    """
    Read the strategy threshold from the environment.

    For now we use a single global threshold:
        STRATEGY_THRESHOLD

    This is the "X" in:
        if price > X → SELL
        if price < X → BUY

    Raises:
        RuntimeError if missing or not parseable as float.
    """
    raw = os.environ.get("STRATEGY_THRESHOLD")
    if raw is None:
        raise RuntimeError(
            "Missing environment variable STRATEGY_THRESHOLD. "
            "Set it to a float, e.g. STRATEGY_THRESHOLD=200.0"
        )

    try:
        value = float(raw)
    except ValueError:
        raise RuntimeError(
            f"Invalid STRATEGY_THRESHOLD={raw!r}, must be a float."
        ) from None

    return value


# ---------------------------------------------------------------------------
# Core orchestrator
# ---------------------------------------------------------------------------


def run_once(
    *,
    cfg: Settings = settings,
    data_client: Optional[DataClient] = None,
    alpaca_client: Optional[AlpacaClient] = None,
) -> TradeDecision:
    """
    Run the strategy once: fetch data, compute decision, optionally trade.

    This is the core function that one ECS task invocation will execute.

    Args:
        cfg: Settings instance, defaults to the global `settings`.
        data_client: Optional injected DataClient (for tests).
        alpaca_client: Optional injected AlpacaClient (for tests).

    Returns:
        TradeDecision produced by the strategy.

    Raises:
        DataClientError: If fetching data fails.
        AlpacaAPIError:  If submitting orders fails.
        RuntimeError:    If configuration (env vars) is invalid.
    """
    symbol = cfg.SYMBOL
    threshold = _get_strategy_threshold()
    dry_run = _get_env_bool("STRATEGY_DRY_RUN", default=True)

    # Lazily construct clients if not injected (useful for tests)
    if data_client is None:
        data_client = DataClient(settings=cfg, logger=logger)
    if alpaca_client is None:
        alpaca_client = AlpacaClient(settings=cfg, logger=logger)

    logger.info(
        "Starting strategy run: symbol=%s qty=%s threshold=%.4f dry_run=%s",
        symbol,
        cfg.ORDER_QTY,
        threshold,
        dry_run,
    )

    # -----------------------------------------------------------------------
    # 1. Fetch data from Enode / RDS via the DataClient
    # -----------------------------------------------------------------------
    quotes = data_client.get_stock_quotes(symbol, as_dataframe=True)

    # Basic emptiness check that works for DataFrames and sequences.
    if quotes is None:
        msg = f"DataClient returned None for stock quotes (symbol={symbol!r})"
        logger.error(msg)
        raise DataClientError(msg)

    is_empty = False
    try:
        is_empty = len(quotes) == 0  # type: ignore[arg-type]
    except TypeError:
        # If len() is not supported, we rely on the strategy to complain later.
        logger.debug("Quotes object for %s does not support len(); skipping empty check.", symbol)

    if is_empty:
        logger.warning(
            "No quotes returned for symbol=%s; skipping strategy and trading.", symbol
        )
        decision = TradeDecision(
            action="HOLD",
            symbol=symbol,
            qty=0,
            last_price=float("nan"),
            threshold=threshold,
            reason="No quotes available from data source.",
        )
        logger.info("Strategy decision (auto-HOLD due to empty data): %s", decision)
        return decision

    # -----------------------------------------------------------------------
    # 2. Run strategy to get a TradeDecision
    # -----------------------------------------------------------------------
    decision = run_dummy_strategy(
        symbol=symbol,
        quotes=quotes,
        threshold=threshold,
        settings=cfg,
    )

    logger.info(
        "Strategy decision: action=%s symbol=%s qty=%s last_price=%.4f threshold=%.4f reason=%s",
        decision.action,
        decision.symbol,
        decision.qty,
        decision.last_price,
        decision.threshold,
        decision.reason,
    )

    # -----------------------------------------------------------------------
    # 3. Safety checks before trading
    # -----------------------------------------------------------------------
    if decision.action == "HOLD":
        logger.info("Decision is HOLD; no order will be submitted.")
        return decision

    if decision.qty <= 0:
        logger.error(
            "Strategy returned non-positive qty=%s; no order will be submitted.",
            decision.qty,
        )
        return decision

    if decision.symbol != symbol:
        logger.error(
            "Strategy symbol=%s does not match configured symbol=%s; "
            "no order will be submitted.",
            decision.symbol,
            symbol,
        )
        return decision

    # -----------------------------------------------------------------------
    # 4. Handle DRY_RUN mode
    # -----------------------------------------------------------------------
    side = "buy" if decision.action == "BUY" else "sell"

    if dry_run:
        logger.info(
            "DRY_RUN is enabled; skipping order submission. "
            "Would submit: side=%s symbol=%s qty=%s last_price=%.4f",
            side,
            decision.symbol,
            decision.qty,
            decision.last_price,
        )
        return decision

    # -----------------------------------------------------------------------
    # 5. Submit order via AlpacaClient
    # -----------------------------------------------------------------------
    logger.info(
        "Submitting live order: side=%s symbol=%s qty=%s",
        side,
        decision.symbol,
        decision.qty,
    )

    order = alpaca_client.submit_market_order(
        symbol=decision.symbol,
        qty=decision.qty,
        side=side,
    )

    # Log key info if the response looks like a dict.
    order_id = None
    status = None
    if isinstance(order, dict):
        order_id = order.get("id")
        status = order.get("status")

    logger.info(
        "Alpaca order submitted: id=%s status=%s raw_response=%s",
        order_id,
        status,
        order,
    )

    logger.info("Strategy run completed successfully for symbol=%s", symbol)
    return decision


# ---------------------------------------------------------------------------
# CLI entrypoint
# ---------------------------------------------------------------------------


def main() -> None:
    """
    CLI entrypoint for the strategy runner.

    This is what you should call from:
        - `python -m strats.main`
        - Docker / ECS CMD
    """
    try:
        run_once()
    except (DataClientError, AlpacaAPIError) as exc:
        logger.error("Strategy run failed with known client error: %s", exc)
        # Re-raise so the process exits non-zero and ECS marks the task as failed.
        raise
    except Exception:
        logger.exception("Unexpected error during strategy run.")
        # Re-raise to fail fast and make debugging easier.
        raise


if __name__ == "__main__":
    main()
