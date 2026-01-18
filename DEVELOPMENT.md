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
