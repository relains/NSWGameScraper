# AI Coding Assistant Instructions for NSWGameScraper

## Project Overview

NSWGameScraper is a cross-platform PyQt6 desktop application for downloading games from nswgame.com. It integrates two external services (JDownloader2 and FlareSolverr) and implements intelligent link management with duplicate detection and cleanup.

## Architecture & Key Components

### Core Service Architecture
The application uses three main service clients that operate independently:

1. **NSWGameScraper** (`app/services/scraper.py`) - Web scraper for nswgame.com
   - Uses BeautifulSoup for HTML parsing
   - Optional FlareSolverr integration for Cloudflare bypass
   - Returns `ScraperResult` with list of `Game` objects containing `DownloadOption` groups

2. **JDownloaderClient** (`app/services/jdownloader_client.py`) - Download manager integration
   - Dual API support: local REST API (preferred) + My.JDownloader cloud API (fallback)
   - Fail-fast pattern: disables API method after first failure to speed up subsequent calls
   - `enable_local_api_attempts` and `enable_cloud_api_attempts` flags prevent repeated failed attempts
   - Key methods: `add_links()`, `add_package()`, `delete_link()` for link management

3. **FlareSolverrClient** (`app/services/flaresolverr_client.py`) - Cloudflare bypass
   - Optional but recommended; app works without it for non-protected content
   - Session management: reuses existing sessions to avoid overhead
   - Health check pattern: verifies availability before use

### Data Models
Located in [app/models/__init__.py](app/models/__init__.py):
- **Game**: Title, category (SWITCH/WII/WII_U/3DS/DS), links, and `download_options` (grouped by type)
- **DownloadOption**: Represents packaged downloads (e.g., "Game: NSP - US", "Update 1.6.15.11") with multiple `GameLink` mirrors
- **DownloadTask**: Tracks download state, progress, and link indices
- **DownloadStatus**: Enum (PENDING, IN_PROGRESS, COMPLETED, FAILED, PAUSED, CANCELLED)

### GUI Architecture
PyQt6 with worker threads for async operations:
- **SettingsDialog** - Configuration management for JDownloader2 and FlareSolverr
- **MainWindow** - Tabbed interface with search, results, and download management
- **Workers**: ScraperWorker, DownloadWorker, HealthCheckWorker (all inherit from QThread with `completed` and `failed` signals)

## Configuration & Environment

Configuration follows the **dotenv + Pydantic pattern**:
- `.env` file auto-created on first run (see `app/utils/config.py:_create_default_config()`)
- **Required**: `JDOWNLOADER_LOCAL_URL` (default: http://localhost:3128)
- **Optional**: `FLARESOLVERR_URL`, `MYJD_EMAIL`, `MYJD_PASSWORD`, `MYJD_DEVICE_NAME`
- **App settings**: `APP_DEBUG`, `APP_LOG_LEVEL`, `APP_THEME`, `DOWNLOAD_TIMEOUT`, `RETRY_ATTEMPTS`

## Critical Patterns & Conventions

### Service Integration Pattern
Services return wrapper objects (e.g., `ScraperResult`) with both data and error fields:
```python
result = scraper.search(query)  # Returns ScraperResult with .games, .error, .total_found
if result.error:
    # Handle gracefully
```

### Worker Thread Pattern
Background operations use QThread with pyqtSignal for communication:
```python
class MyWorker(QThread):
    completed = pyqtSignal(object)  # Emit result
    failed = pyqtSignal(str)        # Emit error message
    
    def run(self):
        try:
            result = do_work()
            self.completed.emit(result)
        except Exception as e:
            self.failed.emit(str(e))
```

### Logging Convention
Centralized logger via `from app.utils import logger`:
- Use: `logger.info()`, `logger.warning()`, `logger.error()`, `logger.debug()`
- Avoid: `print()` statements in services/workers
- File: [app/utils/logger.py](app/utils/logger.py)

### Exception Hierarchy
Custom exceptions in [app/utils/exceptions.py](app/utils/exceptions.py):
- `ScraperException` - Scraping failures
- `JDownloaderException` - JDownloader2 API issues
- `FlareSolverrException` - Cloudflare bypass failures
- Catch at service level, propagate to UI via worker signals

## Developer Workflows

### Running & Testing
```bash
# Install dependencies (Python 3.10+)
pip install -r requirements.txt

# Run application
python -m app.main

# Run tests
pytest tests/ -v
pytest tests/ --cov=app --cov-report=html

# Code quality
black app/ tests/          # Format
flake8 app/ tests/         # Lint
```

### Building Executables
```bash
# Windows
build_windows.bat

# Linux
bash build_linux.sh
```

## Integration Points & External Services

1. **JDownloader2**: Must be running locally or accessible via My.JDownloader
   - Local API: http://localhost:3128 (REST endpoints)
   - Cloud API: My.JDownloader account required (via `myjdapi` library)
   - Used for: adding links as packages, deleting offline links, post-processing

2. **FlareSolverr**: Optional Docker container for Cloudflare bypass
   - Endpoint: http://localhost:8191 (configurable)
   - Health check before each scrape
   - Session-based: creates reusable sessions to minimize overhead

3. **nswgame.com**: Target website
   - Protected by Cloudflare (requires FlareSolverr if protection is active)
   - HTML structure parsed with BeautifulSoup

## Common Modification Points

- **Adding new scraper source**: Duplicate `NSWGameScraper` class pattern, add to services
- **New download service**: Implement similar to `JDownloaderClient` with `health_check()` and service-specific methods
- **New GUI tab/feature**: Inherit from `QWidget`, create worker if async, emit signals to main window
- **Configuration option**: Add to `.env.example`, update `app/utils/config.py` and `ApplicationConfig` dataclass
