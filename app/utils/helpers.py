"""Utility functions."""

import re
import uuid
from typing import List, Optional
from urllib.parse import urljoin, urlparse


def generate_task_id() -> str:
    """Generate unique task ID."""
    return str(uuid.uuid4())


def extract_urls(html_content: str) -> List[str]:
    """
    Extract URLs from HTML content.
    
    Args:
        html_content: HTML string
        
    Returns:
        List of extracted URLs
    """
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]*'
    urls = re.findall(url_pattern, html_content)
    return list(set(urls))  # Remove duplicates


def is_valid_url(url: str) -> bool:
    """
    Validate URL format.
    
    Args:
        url: URL string to validate
        
    Returns:
        True if valid URL, False otherwise
    """
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename by removing invalid characters.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    invalid_chars = r'[<>:"/\\|?*]'
    sanitized = re.sub(invalid_chars, '_', filename)
    sanitized = re.sub(r'_+', '_', sanitized)  # Replace multiple underscores
    return sanitized.strip('_')


def normalize_game_title(title: str) -> str:
    """
    Normalize game title for comparison.
    
    Args:
        title: Game title
        
    Returns:
        Normalized title
    """
    title = title.lower().strip()
    title = re.sub(r'\s+', ' ', title)  # Remove extra whitespace
    title = re.sub(r'[^a-z0-9\s]', '', title)  # Remove special chars
    return title
