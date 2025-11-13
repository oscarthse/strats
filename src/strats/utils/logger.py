import logging
import sys

def _configure_logger() -> logging.Logger:
    logger = logging.getLogger("strats")
    logger.setLevel(logging.INFO)

    # Avoid adding multiple handlers if logger is already configured
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)

        formatter = logging.Formatter(
            fmt="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.propagate = False  # prevent duplicate logs

    return logger

logger = _configure_logger()
