# Development Guide

## Setting Up Development Environment

### Initial Setup

```bash
# Clone repository
git clone https://github.com/relains/NSWGameScraper
cd NSWGameScraper

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate
# Or activate (Linux/Mac)
source venv/bin/activate

# Install development dependencies
pip install -r requirements.txt
pip install pytest pytest-cov black flake8 pyinstaller
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_flaresolverr.py -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html
```

### Code Quality

```bash
# Format code with Black
black app/ tests/

# Check code style
flake8 app/ tests/

# Both combined
black app/ && flake8 app/
```

## Adding New Features

### 1. Create New Service Client

Example: Adding a new download service

```python
# app/services/new_service.py
from app.utils import logger, NewServiceException

class NewServiceClient:
    def __init__(self, config):
        self.config = config
        logger.info("NewService client initialized")
    
    def health_check(self) -> bool:
        """Check if service is available."""
        try:
            # Implementation
            return True
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False
```

### 2. Create New Worker Thread

```python
# app/workers/new_worker.py
from PyQt6.QtCore import QThread, pyqtSignal

class NewWorker(QThread):
    completed = pyqtSignal(object)
    failed = pyqtSignal(str)
    
    def run(self):
        try:
            # Do work
            self.completed.emit(result)
        except Exception as e:
            self.failed.emit(str(e))
```

### 3. Add GUI Components

```python
# app/gui/new_tab.py
from PyQt6.QtWidgets import QWidget, QVBoxLayout

class NewTab(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        # Add widgets
        self.setLayout(layout)
```

## Common Development Tasks

### Adding New Configuration Option

1. Update `.env.example`:
   ```env
   NEW_OPTION=value
   ```

2. Update `app/utils/config.py`:
   ```python
   new_option = os.getenv("NEW_OPTION", "default_value")
   ```

3. Update `app/models/__init__.py` ApplicationConfig dataclass

### Working with JDownloader2 API

The JDownloaderClient provides several methods for interacting with JDownloader2:

#### Basic Operations
```python
from app.services import JDownloaderClient

# Initialize client
jd_client = JDownloaderClient(
    email="your@email.com",
    password="password",
    local_url="http://localhost:3128"
)

# Add links
jd_client.add_links(
    links=["http://example.com/file1.zip", "http://example.com/file2.zip"],
    package_name="My Package"
)
```

#### Post-Processing Operations

```python
# Query LinkGrabber for all packages and links
packages = jd_client.query_linkgrabber()
for pkg_data in packages:
    package = pkg_data['package']
    links = pkg_data['links']
    print(f"Package: {package['name']}, Links: {len(links)}")

# Remove offline/inactive links
removed_count = jd_client.remove_offline_links()
print(f"Removed {removed_count} offline links")

# Normalize duplicate files by size for multi-source downloading
stats = jd_client.normalize_duplicate_files_by_size()
print(f"Normalized {stats['files_renamed']} files across {stats['packages_processed']} packages")
```

#### How Duplicate File Normalization Works

When you have multiple mirrors of the same file:
1. The system groups files by their exact byte size within each package
2. Files with identical sizes are likely the same file from different sources
3. All duplicates are renamed to match the first filename
4. JDownloader2 recognizes files with matching names and sizes as the same file
5. This enables multi-source downloading (downloading chunks from multiple servers)

**Example:**
```python
# Before normalization:
# - game.nsp (5.2 GB)
# - game_mirror1.nsp (5.2 GB)
# - game_copy.nsp (5.2 GB)

stats = jd_client.normalize_duplicate_files_by_size()

# After normalization:
# - game.nsp (5.2 GB)
# - game.nsp (5.2 GB)  [renamed from game_mirror1.nsp]
# - game.nsp (5.2 GB)  [renamed from game_copy.nsp]
#
# JDownloader2 now downloads from all 3 sources simultaneously!
```

### Adding Logging to New Component

```python
from app.utils import logger

logger.debug("Detailed information")
logger.info("General information")
logger.warning("Warning message")
logger.error("Error occurred")
```

### Creating New Database Models

1. Use SQLAlchemy for database models
2. Place in `app/models/`
3. Update database initialization

### Adding Tests

```python
# tests/test_new_feature.py
import pytest
from app.services.new_service import NewServiceClient

@pytest.fixture
def client():
    return NewServiceClient(config)

def test_health_check(client):
    assert client.health_check() is True
```

## Debugging

### Enable Debug Mode

Set in `.env`:
```env
APP_DEBUG=True
APP_LOG_LEVEL=DEBUG
```

This increases logging verbosity and shows more detailed error messages.

### View Logs

```bash
# Windows
type logs\nswgame.log

# Linux
tail -f logs/nswgame.log
```

### Debug FlareSolverr

```bash
# View FlareSolverr logs
docker logs flaresolverr

# Increase FlareSolverr debug level
docker-compose -f docker/docker-compose.yml logs -f flaresolverr
```

## Building for Distribution

### Windows Executable

```bash
# Install PyInstaller
pip install pyinstaller

# Build single executable
pyinstaller --onefile --windowed --name "NSWGame Downloader" app/main.py

# Executable will be in dist/ folder
```

### Linux Package

```bash
# Create AppImage
pip install appimage-builder

# Or create Snap package
snap pack ./
```

## Code Style Guidelines

- Use type hints: `def function(param: str) -> bool:`
- Follow PEP 8 style guide (enforced by Black)
- Write docstrings for all public methods
- Use meaningful variable names
- Keep functions small and focused
- Add error handling with custom exceptions

## Contributing Guidelines

1. Create feature branch: `git checkout -b feature/name`
2. Make changes and write tests
3. Format code: `black app/`
4. Check style: `flake8 app/`
5. Run tests: `pytest tests/`
6. Commit with clear message
7. Push and create Pull Request

## Performance Considerations

### Threading Best Practices

- Always use QThread for long operations
- Emit signals instead of directly updating UI
- Use connection pooling for API clients
- Cache API responses when appropriate

### FlareSolverr Optimization

- Use persistent sessions to reduce overhead
- Pool connections and reuse when possible
- Clean up sessions after use
- Monitor memory usage

### Database Optimization

- Index frequently queried fields
- Use prepared statements
- Implement query caching
- Regular cleanup of old records

## Troubleshooting Development

| Issue | Solution |
|-------|----------|
| Imports not found | Ensure venv is activated and packages installed |
| Tests failing | Check `.env` configuration and service availability |
| GUI not showing | Verify PyQt6 installed: `pip install PyQt6` |
| Slow performance | Enable debug logging to identify bottlenecks |

## Resources

- [PyQt6 Documentation](https://doc.qt.io/qt-6/)
- [Requests Library](https://requests.readthedocs.io/)
- [BeautifulSoup 4](https://www.crummy.com/software/BeautifulSoup/)
- [Python asyncio](https://docs.python.org/3/library/asyncio.html)

## Future Enhancements

- [ ] Dark/Light theme switcher
- [ ] Database persistence of download history
- [ ] Advanced filtering and search
- [ ] Webhook notifications
- [ ] Cloud sync for settings
- [ ] Mobile app companion
