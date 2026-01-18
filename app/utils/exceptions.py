"""Custom exceptions."""


class QuasarrException(Exception):
    """Base exception for Quasarr application."""
    pass


class ConfigException(QuasarrException):
    """Configuration-related exception."""
    pass


class FlareSolverrException(QuasarrException):
    """FlareSolverr service exception."""
    pass


class QuasarrAPIException(QuasarrException):
    """Quasarr API exception."""
    pass


class JDownloaderException(QuasarrException):
    """JDownloader2 service exception."""
    pass


class ScraperException(QuasarrException):
    """Web scraper exception."""
    pass


class NetworkException(QuasarrException):
    """Network connectivity exception."""
    pass


class TimeoutException(QuasarrException):
    """Operation timeout exception."""
    pass
