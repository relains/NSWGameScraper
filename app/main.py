"""Main application entry point."""

import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.gui.main_window import main
from app.utils import setup_logger

logger = setup_logger(__name__)


if __name__ == "__main__":
    logger.info("Starting NSWGame Downloader")
    main()
