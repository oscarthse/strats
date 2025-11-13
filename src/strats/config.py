import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    REQUIRED_VARS = [
        "ENODE_API_URL",
        "ENODE_API_KEY",
        "ALPACA_API_KEY",
        "ALPACA_SECRET_KEY",
    ]

    def __init__(self):
        # Validate required vars
        missing = [name for name in self.REQUIRED_VARS if name not in os.environ]
        if missing:
            missing_str = ", ".join(missing)
            raise RuntimeError(f"Missing required environment variables: {missing_str}")

        self.ENODE_API_URL = os.environ["ENODE_API_URL"]
        self.ENODE_API_KEY = os.environ["ENODE_API_KEY"]
        self.ALPACA_API_KEY = os.environ["ALPACA_API_KEY"]
        self.ALPACA_SECRET_KEY = os.environ["ALPACA_SECRET_KEY"]

        # Optional settings with defaults
        self.ALPACA_BASE_URL = os.environ.get(
            "ALPACA_BASE_URL", "https://paper-api.alpaca.markets"
        )
        self.SYMBOL = os.environ.get("STRATEGY_SYMBOL", "AAPL")

        qty_raw = os.environ.get("STRATEGY_ORDER_QTY", "1")
        try:
            self.ORDER_QTY = int(qty_raw)
        except ValueError:
            raise RuntimeError(
                f"Invalid STRATEGY_ORDER_QTY={qty_raw!r}, must be an integer."
            )

settings = Settings()
