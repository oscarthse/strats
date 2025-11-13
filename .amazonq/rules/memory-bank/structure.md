# Project Structure

## Directory Organization

```
strats/
├── src/strats/              # Main application package
│   ├── clients/             # External API client implementations
│   │   ├── alpaca_client.py # Alpaca trading API client
│   │   └── data_client.py   # Enode data API client
│   ├── strategy/            # Trading strategy implementations
│   │   └── dummy_strategy.py # Example strategy implementation
│   ├── utils/               # Utility modules
│   │   └── logger.py        # Logging configuration
│   ├── config.py            # Configuration management
│   └── main.py              # Application entry point
├── .env                     # Environment variables (API keys, settings)
├── pyproject.toml           # Project dependencies and metadata
├── Dockerfile               # Container configuration
└── README.md                # Project documentation
```

## Core Components

### Clients Layer (`clients/`)
Handles external API integrations:
- **alpaca_client.py**: Manages trading operations (orders, positions, account info)
- **data_client.py**: Fetches market data from Enode API

### Strategy Layer (`strategy/`)
Contains trading strategy implementations:
- **dummy_strategy.py**: Example strategy demonstrating the strategy interface
- Strategies implement decision logic for buy/sell signals

### Configuration (`config.py`)
Centralized configuration management loading from environment variables:
- API credentials and endpoints
- Strategy parameters (symbol, quantity, thresholds)
- Safety controls (dry-run mode)

### Application Entry (`main.py`)
Orchestrates the trading system:
- Initializes clients and strategies
- Manages execution loop
- Coordinates data fetching and trade execution

## Architectural Patterns

### Client-Strategy Pattern
Separation between data/execution clients and strategy logic enables:
- Independent testing of strategies
- Easy swapping of data sources or brokers
- Clear separation of concerns

### Configuration-Driven Design
Environment-based configuration allows:
- Different settings for development/production
- Secure credential management
- Easy parameter tuning without code changes

### Modular Strategy Framework
Strategy classes can be developed independently and plugged into the main execution engine.
