"""Configuration management."""

import os
from pathlib import Path
from dotenv import load_dotenv
from app.models import ApplicationConfig
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


def _create_default_config() -> None:
    """Create default .env configuration file."""
    default_config = """# JDownloader2 Configuration (Local API)
JDOWNLOADER_LOCAL_URL=http://localhost:3128

# My.JDownloader Cloud API (optional)
# If you want to use My.JDownloader cloud API instead of local API,
# uncomment and fill in these credentials:
#MYJD_EMAIL=your_email@example.com
#MYJD_PASSWORD=your_password
#MYJD_DEVICE_NAME=your_device_name

# FlareSolverr Configuration (optional)
# FlareSolverr helps bypass Cloudflare protection
# If you don't have FlareSolverr, leave this empty or comment it out
#FLARESOLVERR_URL=http://localhost:8191

# Application Settings
APP_DEBUG=False
APP_LOG_LEVEL=INFO
APP_THEME=dark

# Database
DB_PATH=./data/nswgame.db

# Download Settings
DOWNLOAD_TIMEOUT=300
RETRY_ATTEMPTS=3
RETRY_DELAY=5

# Normalization Settings
NORMALIZE_SIZE_TOLERANCE=3.0
"""
    
    try:
        with open(".env", "w", encoding="utf-8") as f:
            f.write(default_config)
        logger.info("Created default .env configuration file")
    except Exception as e:
        logger.error(f"Failed to create .env file: {e}")


def load_config() -> ApplicationConfig:
    """
    Load configuration from environment variables and .env file.
    
    Returns:
        ApplicationConfig instance
        
    Raises:
        ValueError: If required configuration is missing
    """
    # Load .env file
    env_path = Path(".env")
    if env_path.exists():
        load_dotenv(env_path)
        logger.debug("Loaded configuration from .env file")
    else:
        logger.warning(".env file not found, creating default configuration")
        # Create default .env file for first run
        _create_default_config()
        load_dotenv(env_path)
    
    # Configuration with defaults
    jdownloader_local_url = os.getenv("JDOWNLOADER_LOCAL_URL", "http://localhost:3128")
    flaresolverr_url = os.getenv("FLARESOLVERR_URL")  # Optional
    # Optional My.JDownloader cloud API
    myjd_email = os.getenv("MYJD_EMAIL")
    myjd_password = os.getenv("MYJD_PASSWORD")
    myjd_device_name = os.getenv("MYJD_DEVICE_NAME")
    
    # Optional configuration with defaults
    app_debug = os.getenv("APP_DEBUG", "False").lower() == "true"
    app_log_level = os.getenv("APP_LOG_LEVEL", "INFO")
    app_theme = os.getenv("APP_THEME", "dark")
    db_path = os.getenv("DB_PATH", "./data/nswgame.db")
    download_timeout = int(os.getenv("DOWNLOAD_TIMEOUT", "300"))
    retry_attempts = int(os.getenv("RETRY_ATTEMPTS", "3"))
    retry_delay = int(os.getenv("RETRY_DELAY", "5"))
    normalize_size_tolerance = float(os.getenv("NORMALIZE_SIZE_TOLERANCE", "3.0"))
    
    config = ApplicationConfig(
        jdownloader_local_url=jdownloader_local_url,
        flaresolverr_url=flaresolverr_url,
        myjd_email=myjd_email,
        myjd_password=myjd_password,
        myjd_device_name=myjd_device_name,
        app_debug=app_debug,
        app_log_level=app_log_level,
        app_theme=app_theme,
        db_path=db_path,
        download_timeout=download_timeout,
        retry_attempts=retry_attempts,
        retry_delay=retry_delay,
        normalize_size_tolerance=normalize_size_tolerance,
    )
    
    logger.debug(f"Configuration loaded: FlareSolverr={flaresolverr_url}")
    return config


def save_config(config: ApplicationConfig, path: str = ".env") -> None:
    """
    Save configuration to .env file.
    
    Args:
        config: ApplicationConfig instance
        path: Path to save .env file
    """
    env_content = f"""# JDownloader2 Configuration (Local API)
JDOWNLOADER_LOCAL_URL={config.jdownloader_local_url}

# My.JDownloader Cloud API (optional)
MYJD_EMAIL={config.myjd_email or ''}
MYJD_PASSWORD={config.myjd_password or ''}
MYJD_DEVICE_NAME={config.myjd_device_name or ''}

# FlareSolverr Configuration
FLARESOLVERR_URL={config.flaresolverr_url}

# Application Settings
APP_DEBUG={config.app_debug}
APP_LOG_LEVEL={config.app_log_level}
APP_THEME={config.app_theme}

# Database
DB_PATH={config.db_path}

# Download Settings
DOWNLOAD_TIMEOUT={config.download_timeout}
RETRY_ATTEMPTS={config.retry_attempts}
RETRY_DELAY={config.retry_delay}

# Normalization Settings
NORMALIZE_SIZE_TOLERANCE={config.normalize_size_tolerance}
"""
    
    with open(path, "w") as f:
        f.write(env_content)
    
    logger.debug(f"Configuration saved to {path}")
