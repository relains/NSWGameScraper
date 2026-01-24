"""Data models for the application."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from enum import Enum


class DownloadStatus(str, Enum):
    """Download status enumeration."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"
    CANCELLED = "cancelled"


class GameCategory(str, Enum):
    """Game category enumeration."""
    SWITCH = "switch"
    WII = "wii"
    WII_U = "wii_u"
    THREE_DS = "3ds"
    DS = "ds"
    UNKNOWN = "unknown"


@dataclass
class GameLink:
    """Represents a download link for a game."""
    url: str
    title: str
    size: Optional[str] = None
    uploader: Optional[str] = None
    date_added: datetime = field(default_factory=datetime.now)


@dataclass
class DownloadOption:
    """Represents a download option with multiple links."""
    name: str  # e.g., "Game: NSP - US", "Update 1.6.15.11"
    description: str  # e.g., "Base game", "Update v1245184"
    links: List[GameLink] = field(default_factory=list)  # Available mirrors/sources
    selected: bool = False  # User's choice


@dataclass
class Game:
    """Represents a game from nswgame.com."""
    title: str
    game_id: str
    category: GameCategory
    cover_url: Optional[str] = None
    description: Optional[str] = None
    game_url: Optional[str] = None
    download_options: List[DownloadOption] = field(default_factory=list)  # Organized download choices
    links: List[GameLink] = field(default_factory=list)  # Legacy: all links flat (for backwards compatibility)
    release_date: Optional[str] = None
    size: Optional[str] = None
    date_found: datetime = field(default_factory=datetime.now)
    tags: List[str] = field(default_factory=list)


@dataclass
class DownloadTask:
    """Represents a download task."""
    task_id: str
    game: Game
    links: List[str]
    status: DownloadStatus = DownloadStatus.PENDING
    progress: float = 0.0
    current_link_index: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    download_path: Optional[str] = None
    selected_options: Optional[List[DownloadOption]] = None  # Grouped download options for package creation


@dataclass
class ApplicationConfig:
    """Application configuration."""
    jdownloader_local_url: str
    flaresolverr_url: Optional[str] = None
    # Optional My.JDownloader cloud API credentials
    myjd_email: Optional[str] = None
    myjd_password: Optional[str] = None
    myjd_device_name: Optional[str] = None
    app_debug: bool = False
    app_log_level: str = "INFO"
    app_theme: str = "dark"
    db_path: str = "./data/nswgame.db"
    download_timeout: int = 300
    retry_attempts: int = 3
    retry_delay: int = 5
    normalize_size_tolerance: float = 3.0


@dataclass
class ScraperResult:
    """Result from scraping operation."""
    games: List[Game]
    total_found: int
    search_query: str
    timestamp: datetime = field(default_factory=datetime.now)
    error: Optional[str] = None
