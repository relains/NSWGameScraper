"""Utility package."""

from app.utils.logger import setup_logger, logger
from app.utils.config import load_config, save_config
from app.utils.exceptions import (
    QuasarrException,
    ConfigException,
    FlareSolverrException,
    QuasarrAPIException,
    JDownloaderException,
    ScraperException,
    NetworkException,
    TimeoutException,
)
from app.utils.helpers import (
    generate_task_id,
    extract_urls,
    is_valid_url,
    sanitize_filename,
    normalize_game_title,
)

__all__ = [
    "setup_logger",
    "logger",
    "load_config",
    "save_config",
    "QuasarrException",
    "ConfigException",
    "FlareSolverrException",
    "QuasarrAPIException",
    "JDownloaderException",
    "ScraperException",
    "NetworkException",
    "TimeoutException",
    "generate_task_id",
    "extract_urls",
    "is_valid_url",
    "sanitize_filename",
    "normalize_game_title",
]
