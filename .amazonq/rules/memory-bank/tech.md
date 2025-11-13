# Technology Stack

## Programming Language
- **Python 3.11+**: Core language for the project

## Core Dependencies

### Trading & Quantitative Libraries
- **enode-quant (>=0.1.6)**: Quantitative trading utilities and data structures

### Development Tools
- **jupyter (>=1.1.1)**: Interactive development and analysis notebooks
- **python-dotenv (>=1.0.0)**: Environment variable management

## External APIs

### Market Data
- **Enode Data API**: Real-time and historical market data
  - Endpoint: `https://wo1fc0chg6.execute-api.eu-north-1.amazonaws.com/prod/query`
  - Authentication: API key-based

### Trading Execution
- **Alpaca Trading API**: Paper and live trading execution
  - Paper Trading URL: `https://paper-api.alpaca.markets`
  - Authentication: API key + secret key

## Build System
- **uv**: Modern Python package manager (lock file present)
- **pyproject.toml**: PEP 621 compliant project configuration

## Containerization
- **Docker**: Container support via Dockerfile for deployment

## Development Commands

### Setup
```bash
# Install dependencies
uv sync

# Set up environment variables
cp .env.example .env  # Edit with your API keys
```

### Running
```bash
# Run the trading strategy
python -m strats.main

# Launch Jupyter for analysis
jupyter notebook
```

### Configuration
Environment variables in `.env`:
- `ENODE_API_URL`, `ENODE_API_KEY`: Data API configuration
- `ALPACA_API_KEY`, `ALPACA_SECRET_KEY`, `ALPACA_BASE_URL`: Trading API configuration
- `STRATEGY_SYMBOL`, `STRATEGY_ORDER_QTY`, `STRATEGY_THRESHOLD`: Strategy parameters
- `STRATEGY_DRY_RUN`: Safety switch (true/false)

## Python Version Management
- `.python-version`: Specifies exact Python version for consistency
