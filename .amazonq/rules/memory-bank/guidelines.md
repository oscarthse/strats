# Development Guidelines

## Code Quality Standards

### Import Organization
- **Future imports first**: Always use `from __future__ import annotations` at the top for forward reference support
- **Standard library imports**: Group standard library imports (os, logging, typing)
- **Third-party imports**: Separate third-party dependencies (requests, pandas)
- **Local imports**: Import local modules last (strats.config, strats.utils)

### Type Annotations
- **Comprehensive typing**: All function signatures include type hints for parameters and return values
- **Typing imports**: Use `from typing import Optional, Literal, Any, Dict, List, Mapping, Sequence`
- **Literal types**: Use `Literal` for restricted string values (e.g., `Literal["buy", "sell"]`)
- **Optional parameters**: Explicitly mark optional parameters with `Optional[Type]`

### Naming Conventions
- **Snake_case**: Use snake_case for functions, variables, and module names
- **PascalCase**: Use PascalCase for class names (e.g., `AlpacaClient`, `DataClient`, `TradeDecision`)
- **UPPER_CASE**: Use UPPER_CASE for constants and class-level configuration (e.g., `REQUIRED_VARS`)
- **Private helpers**: Prefix internal helper functions with underscore (e.g., `_get_env_bool`, `_extract_last_price`, `_request`)

### Documentation Standards
- **Docstrings**: All public functions and classes have comprehensive docstrings
- **Google-style format**: Use Google-style docstrings with Args, Returns, Raises sections
- **Inline comments**: Use section separators with dashes for logical grouping:
  ```python
  # -----------------------------------------------------------------------
  # Section Name
  # -----------------------------------------------------------------------
  ```

## Architectural Patterns

### Dependency Injection Pattern
- **Constructor injection**: All clients accept optional `settings` and `logger` parameters
- **Default fallbacks**: Provide global defaults while allowing test injection:
  ```python
  def __init__(self, settings: Optional[Settings] = None, logger: Optional[logging.Logger] = None):
      self._settings = settings or global_settings
      self._logger = logger or default_logger
  ```
- **Testability**: This pattern enables easy mocking and testing

### Error Handling Strategy
- **Custom exceptions**: Define domain-specific exceptions (e.g., `AlpacaAPIError`, `DataClientError`)
- **Exception enrichment**: Include context in exceptions (status codes, response bodies)
- **Error propagation**: Re-raise exceptions with context using `from exc` syntax
- **Fail-fast**: Let exceptions bubble up to fail tasks explicitly for debugging

### Configuration Management
- **Environment-based**: All configuration loaded from environment variables via `.env`
- **Validation on startup**: Validate required variables in `Settings.__init__`
- **Type conversion**: Convert and validate types (int, float, bool) with clear error messages
- **Defaults for optional**: Provide sensible defaults for non-critical settings

### Logging Practices
- **Structured logging**: Use parameterized logging with `%s` placeholders:
  ```python
  logger.info("Fetching data for symbol=%s with threshold=%.4f", symbol, threshold)
  ```
- **Log levels**:
  - `DEBUG`: Detailed data (responses, extracted values)
  - `INFO`: Key operations (API calls, decisions, order submissions)
  - `WARNING`: Recoverable issues (empty data)
  - `ERROR`: Failures requiring attention
- **Context in logs**: Always include relevant identifiers (symbol, order_id, status)

## Common Implementation Patterns

### Client Wrapper Pattern
All external API clients follow this structure:
```python
class SomeClient:
    def __init__(self, settings: Optional[Settings] = None, logger: Optional[logging.Logger] = None):
        self._settings = settings or global_settings
        self._logger = logger or default_logger
        # Initialize session/connection
    
    def _request(self, ...):
        # Internal HTTP/API helper with error handling
        
    def public_method(self, ...):
        # Public API with logging and error wrapping
```

### Data Extraction Pattern
When handling flexible data structures (DataFrames, lists, dicts):
```python
def _extract_value(data: Any) -> Type:
    # Case 1: pandas DataFrame
    if hasattr(data, "iloc") and hasattr(data, "columns"):
        # Handle DataFrame logic
        
    # Case 2: list of dicts
    if isinstance(data, Sequence) and not isinstance(data, (str, bytes)):
        # Handle sequence logic
        
    # Fallback: raise descriptive error
    raise ValueError(f"Unsupported data type: {type(data).__name__}")
```

### Strategy Decision Pattern
Strategies return structured decisions using dataclasses:
```python
@dataclass
class TradeDecision:
    action: Literal["BUY", "SELL", "HOLD"]
    symbol: str
    qty: int
    last_price: float
    threshold: float
    reason: str
```

### Safety Checks Pattern
Before executing trades, perform validation:
```python
# Check decision type
if decision.action == "HOLD":
    return decision

# Validate quantity
if decision.qty <= 0:
    logger.error("Invalid qty=%s", decision.qty)
    return decision

# Validate symbol match
if decision.symbol != expected_symbol:
    logger.error("Symbol mismatch")
    return decision

# Check dry-run mode
if dry_run:
    logger.info("DRY_RUN enabled; skipping execution")
    return decision
```

## API Usage Patterns

### Enode Quant SDK Usage
```python
# Set environment variables BEFORE importing SDK
os.environ.setdefault("ENODE_API_URL", settings.ENODE_API_URL)
os.environ.setdefault("ENODE_API_KEY", settings.ENODE_API_KEY)

from enode_quant import get_stock_quotes, get_stock_candles

# Wrap SDK calls with error handling
try:
    result = sdk_get_stock_quotes(symbol, **kwargs)
except Exception as exc:
    raise DataClientError(f"Failed to fetch: {exc!r}") from exc
```

### Alpaca API Usage
```python
# Use requests.Session for connection pooling
self._session = requests.Session()
self._session.headers.update({
    "APCA-API-KEY-ID": settings.ALPACA_API_KEY,
    "APCA-API-SECRET-KEY": settings.ALPACA_SECRET_KEY,
    "Content-Type": "application/json",
})

# Normalize URLs
self._base_url = settings.ALPACA_BASE_URL.rstrip("/")

# Handle responses consistently
if not response.ok:
    raise AlpacaAPIError(msg, status_code=response.status_code, response_body=body)
```

## Code Idioms

### Boolean Environment Variables
```python
def _get_env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    value = raw.strip().lower()
    if value in ("1", "true", "yes", "y", "on"):
        return True
    if value in ("0", "false", "no", "n", "off"):
        return False
    raise RuntimeError(f"Invalid value for {name}={raw!r}")
```

### Defensive Data Validation
```python
# Check for None
if data is None:
    raise DataClientError("Received None")

# Check for emptiness (works for DataFrames and sequences)
is_empty = False
try:
    is_empty = len(data) == 0
except TypeError:
    logger.debug("Data does not support len(); skipping check")
```

### HTTP Request Pattern
```python
try:
    response = self._session.request(method=method, url=url, json=payload, timeout=self._timeout)
except requests.RequestException as exc:
    raise CustomAPIError(f"Error: {exc!r}", status_code=-1, response_body=None) from exc

# Parse JSON with fallback
try:
    body = response.json()
except ValueError:
    body = response.text
```

## Testing Considerations

### Dependency Injection for Tests
All components accept optional dependencies:
```python
# Production usage
client = AlpacaClient()

# Test usage with mocks
client = AlpacaClient(settings=mock_settings, logger=mock_logger)
```

### Main Function Structure
```python
def run_once(*, cfg: Settings = settings, data_client: Optional[DataClient] = None, 
             alpaca_client: Optional[AlpacaClient] = None) -> TradeDecision:
    # Lazily construct clients if not injected
    if data_client is None:
        data_client = DataClient(settings=cfg, logger=logger)
    # ... rest of logic
```

## Project-Specific Conventions

### Module Organization
- `clients/`: External API wrappers (data sources, brokers)
- `strategy/`: Trading logic and decision algorithms
- `utils/`: Cross-cutting concerns (logging, helpers)
- `config.py`: Centralized configuration
- `main.py`: Orchestration and entry point

### Global Instances
```python
# Create singleton settings instance
settings = Settings()

# Import and use in modules
from strats.config import settings as global_settings
```

### CLI Entry Points
```python
def main() -> None:
    try:
        run_once()
    except (DataClientError, AlpacaAPIError) as exc:
        logger.error("Known error: %s", exc)
        raise
    except Exception:
        logger.exception("Unexpected error")
        raise

if __name__ == "__main__":
    main()
```
