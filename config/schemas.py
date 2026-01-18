"""Configuration schema and validation."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class DatabaseConfig:
    """Database configuration."""
    path: str = "./data/nswgame.db"
    
    def __str__(self):
        return f"Database: {self.path}"


@dataclass
class LoggingConfig:
    """Logging configuration."""
    level: str = "INFO"
    file_path: str = "./logs/nswgame.log"
    max_size_mb: int = 10
    backup_count: int = 5
    
    def __str__(self):
        return f"Logging: {self.level} -> {self.file_path}"


@dataclass
class ThemeConfig:
    """Theme configuration."""
    name: str = "dark"
    font_size: int = 10
    
    def __str__(self):
        return f"Theme: {self.name} (size: {self.font_size}pt)"
