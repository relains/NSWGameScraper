"""Worker threads for background operations."""

from PyQt6.QtCore import QThread, pyqtSignal, QObject
from typing import List, Optional, Dict, Any
from app.models import Game, DownloadTask, ScraperResult
from app.services import FlareSolverrClient, NSWGameScraper, JDownloaderClient
from app.utils import logger, JDownloaderException
import json


class ScraperWorker(QThread):
    """Worker thread for web scraping operations."""
    
    # Signals
    search_started = pyqtSignal(str)
    search_completed = pyqtSignal(ScraperResult)
    search_failed = pyqtSignal(str)
    progress_update = pyqtSignal(str)
    
    def __init__(self, scraper: NSWGameScraper, query: str):
        """
        Initialize scraper worker.
        
        Args:
            scraper: NSWGameScraper instance
            query: Search query
        """
        super().__init__()
        self.scraper = scraper
        self.query = query
    
    def run(self):
        """Execute scraping operation."""
        try:
            self.search_started.emit(self.query)
            self.progress_update.emit(f"Searching for: {self.query}")
            
            result = self.scraper.search(self.query)
            
            if result.error:
                self.search_failed.emit(result.error)
            else:
                self.search_completed.emit(result)
        
        except Exception as e:
            logger.error(f"Scraper worker error: {e}")
            self.search_failed.emit(str(e))


class DownloadWorker(QThread):
    """Worker thread for download operations."""
    
    # Signals
    download_started = pyqtSignal(DownloadTask)
    download_progress = pyqtSignal(DownloadTask, float)
    progress_update = pyqtSignal(str)  # Text progress update
    download_completed = pyqtSignal(DownloadTask)
    download_failed = pyqtSignal(DownloadTask, str)
    
    def __init__(self, task: DownloadTask, jdownloader_client: JDownloaderClient, 
                 flaresolverr_client: Optional[FlareSolverrClient] = None):
        """
        Initialize download worker.
        
        Args:
            task: DownloadTask instance
            jdownloader_client: JDownloaderClient instance
            flaresolverr_client: Optional FlareSolverr client for CF bypass
        """
        super().__init__()
        self.task = task
        self.jdownloader = jdownloader_client
        self.flaresolverr = flaresolverr_client
    
    def run(self):
        """Execute download operation."""
        try:
            self.download_started.emit(self.task)
            
            logger.debug(f"Starting download task: {self.task.task_id}")
            logger.info(f"Starting download for: {self.task.game.title} with {len(self.task.links)} links")
            
            # Try to add links to JDownloader2 with Cloudflare bypass
            if self.task.links:
                # Get Cloudflare cookies if FlareSolverr is available
                cf_cookies = None
                cf_headers = None
                
                if self.flaresolverr and self.task.game.game_url:
                    logger.debug("Using FlareSolverr to get Cloudflare cookies...")
                    try:
                        # Create session and get page with CF bypass
                        session_id = self.flaresolverr.create_session()
                        response = self.flaresolverr.request_get(
                            self.task.game.game_url,
                            session_id=session_id
                        )
                        
                        # Extract cookies and headers
                        cf_cookies = self._extract_cookies_from_response(response)
                        cf_headers = self._extract_headers_from_response(response)
                        
                        logger.debug(f"Got {len(cf_cookies)} characters of cookies from FlareSolverr")
                        
                        # Clean up session
                        self.flaresolverr.destroy_session(session_id)
                    
                    except Exception as fs_error:
                        logger.warning(f"FlareSolverr failed: {fs_error}")
                        logger.debug("Continuing without Cloudflare bypass...")
                else:
                    logger.info("FlareSolverr not available, creating crawljob without cookies")
                
                # Try to use JDownloader2 API with DirectHTTP links
                try:
                    # Prepare links - send as regular HTTPS URLs
                    # JDownloader will automatically use DirectHTTP plugin for direct download links
                    # The directhttp:// prefix doesn't work via API
                    
                    if cf_cookies and cf_headers:
                        logger.debug(f"Will send with CF cookies via API")
                    
                    # Quick pre-check: if no API is available/configured, skip API entirely
                    api_available = False
                    try:
                        api_available = self.jdownloader.health_check()
                    except Exception as hc_error:
                        logger.debug(f"Health check error: {hc_error}")
                        api_available = False
                    if not api_available:
                        logger.info("JDownloader API not configured/available; saving crawljob directly")
                        raise JDownloaderException("API not available")
                    
                    # Check if we have grouped download options
                    if self.task.selected_options:
                        logger.debug(f"Adding packages with mirror selection...")
                        self.progress_update.emit("Adding download packages to JDownloader2...")
                        success_count = 0
                        total_links = 0
                        total_to_add = sum(len(opt.links) for opt in self.task.selected_options)
                        
                        api_fatal_failure = False
                        for option in self.task.selected_options:
                            # For each option, create one package PER LINK (mirror)
                            # This way JD2 sees multiple packages with same name = mirrors/variants
                            # JD2 will intelligently select which one to download
                            
                            for idx, link in enumerate(option.links, 1):
                                # Each link becomes its own package with same name
                                # This tells JD2 these are mirrors, not archive parts
                                package_name = f"{self.task.game.title} - {option.name}"
                                
                                # Emit progress update
                                progress_text = f"Adding '{option.name}' mirror {idx}/{len(option.links)}..."
                                self.progress_update.emit(progress_text)
                                logger.debug(progress_text)
                                
                                try:
                                    success = self.jdownloader.add_links(
                                        [link.url],  # Single link per package
                                        package_name=package_name,
                                        cookies=cf_cookies,
                                        headers=cf_headers
                                    )
                                    if success:
                                        logger.debug(f"Added mirror for '{package_name}': {link.title or link.url[:50]}")
                                        success_count += 1
                                        total_links += 1
                                    else:
                                        logger.warning(f"Failed to add mirror for '{package_name}'")
                                except Exception as e:
                                    logger.error(f"Error adding mirror to '{package_name}': {e}")
                                    # If API method is now disabled, stop trying further mirrors
                                    api_fatal_failure = True
                                    break
                            if api_fatal_failure:
                                break
                        
                        if success_count > 0 and not api_fatal_failure:
                            self.progress_update.emit(f"Successfully added {total_links} mirrors!")
                            logger.info(f"Successfully added {total_links} mirrors across {len(self.task.selected_options)} package(s)")
                            
                            # Post-processing: clean up offline links and normalize duplicates
                            try:
                                self.progress_update.emit("Cleaning up offline links...")
                                offline_removed = self.jdownloader.remove_offline_links()
                                if offline_removed > 0:
                                    logger.info(f"Removed {offline_removed} offline links")
                                    self.progress_update.emit(f"Removed {offline_removed} offline links")
                                
                                self.progress_update.emit("Normalizing duplicate files by size...")
                                stats = self.jdownloader.normalize_duplicate_files_by_size()
                                if stats['files_renamed'] > 0:
                                    logger.info(f"Normalized {stats['files_renamed']} duplicate files across {stats['packages_processed']} packages")
                                    self.progress_update.emit(f"Normalized {stats['files_renamed']} duplicate files")
                            except Exception as cleanup_error:
                                logger.warning(f"Post-processing failed (non-fatal): {cleanup_error}")
                                # Don't fail the entire operation if cleanup fails
                            
                            self.download_completed.emit(self.task)
                        else:
                            raise Exception(f"Failed to add any mirrors via API")
                    else:
                        # Fallback: single package with all links
                        success = self.jdownloader.add_links(
                            self.task.links,
                            package_name=self.task.game.title,
                            cookies=cf_cookies,
                            headers=cf_headers
                        )
                        
                        if success:
                            logger.info(f"Successfully added {len(self.task.links)} links to JDownloader2 via API")
                            
                            # Post-processing: clean up offline links and normalize duplicates
                            try:
                                self.progress_update.emit("Cleaning up offline links...")
                                offline_removed = self.jdownloader.remove_offline_links()
                                if offline_removed > 0:
                                    logger.info(f"Removed {offline_removed} offline links")
                                    self.progress_update.emit(f"Removed {offline_removed} offline links")
                                
                                self.progress_update.emit("Normalizing duplicate files by size...")
                                stats = self.jdownloader.normalize_duplicate_files_by_size()
                                if stats['files_renamed'] > 0:
                                    logger.info(f"Normalized {stats['files_renamed']} duplicate files across {stats['packages_processed']} packages")
                                    self.progress_update.emit(f"Normalized {stats['files_renamed']} duplicate files")
                            except Exception as cleanup_error:
                                logger.warning(f"Post-processing failed (non-fatal): {cleanup_error}")
                                # Don't fail the entire operation if cleanup fails
                            
                            self.download_completed.emit(self.task)
                        else:
                            raise Exception("API returned success=False")
                
                except Exception as jd_error:
                    logger.warning(f"JDownloader2 API failed: {jd_error}")
                    logger.debug("Falling back to folder watch method...")
                    
                    # Fallback to folder watch
                    try:
                        self._save_to_jd2_crawljob(
                            self.task.links,
                            self.task.game.title,
                            cf_cookies,
                            cf_headers
                        )
                        
                        logger.info(f"Download links saved to folder watch: {self.task.game.title}")
                        self.download_completed.emit(self.task)
                    
                    except Exception as fallback_error:
                        logger.error(f"Both API and folder watch failed: {fallback_error}")
                        raise
            else:
                raise Exception("No download links available")
        
        except Exception as e:
            logger.error(f"Download worker error: {e}")
            logger.error(f"Download failed for {self.task.game.title}: {e}")
            self.download_failed.emit(self.task, str(e))
    
    def _extract_cookies_from_response(self, response: Dict[str, Any]) -> str:
        """
        Extract cookies from FlareSolverr response in JD2 format.
        
        Args:
            response: FlareSolverr response dictionary
            
        Returns:
            Cookie string in format: "name1=value1; name2=value2"
        """
        cookies_list = response.get("solution", {}).get("cookies", [])
        if not cookies_list:
            return ""
        
        # Format: name=value; name2=value2
        cookie_parts = []
        for cookie in cookies_list:
            name = cookie.get("name", "")
            value = cookie.get("value", "")
            if name and value:
                cookie_parts.append(f"{name}={value}")
        
        return "; ".join(cookie_parts)
    
    def _extract_headers_from_response(self, response: Dict[str, Any]) -> List[List[str]]:
        """
        Extract headers from FlareSolverr response in JD2 format.
        
        Args:
            response: FlareSolverr response dictionary
            
        Returns:
            List of [header_name, header_value] pairs
        """
        user_agent = response.get("solution", {}).get("userAgent", "")
        headers = []
        
        if user_agent:
            headers.append(["User-Agent", user_agent])
        
        # Add common headers for download requests
        headers.append(["Accept", "*/*"])
        headers.append(["Accept-Language", "en-US,en;q=0.9"])
        
        return headers
    
    def _save_to_jd2_crawljob(self, links: List[str], package_name: str,
                               cookies: Optional[str] = None,
                               headers: Optional[List[List[str]]] = None):
        """
        Save links to JDownloader2 folder watch as .crawljob file.
        
        Args:
            links: List of download URLs
            package_name: Package name for JD2
            cookies: Optional cookie string
            headers: Optional list of headers
        """
        import tempfile
        from pathlib import Path
        import os
        
        # Try to find JDownloader2 folder watch directory
        jd_watch_folders = [
            Path.home() / "AppData/Roaming/JDownloader2.0/folderwatch",
            Path.home() / "AppData/Local/JDownloader2.0/folderwatch",
            Path.home() / ".jdownloader/folderwatch",
            Path("/opt/JDownloader/folderwatch"),  # Linux
        ]
        
        watch_folder = None
        for folder in jd_watch_folders:
            if folder.exists():
                watch_folder = folder
                logger.debug(f"Found JDownloader2 folder watch: {watch_folder}")
                break
        
        # If no watch folder found, use temp directory
        if not watch_folder:
            watch_folder = Path(tempfile.gettempdir()) / "nswgame_jd2_links"
            watch_folder.mkdir(exist_ok=True)
            logger.debug(f"Using temp folder: {watch_folder}")
        
        # Create .crawljob file (JD2 understands this format)
        safe_name = package_name.replace(' ', '_').replace('/', '_')
        crawljob_file = watch_folder / f"{safe_name}.crawljob"
        
        # Build crawljob JSON structure
        crawljob_data = {
            "packageName": package_name,
            "text": "\n".join(links),
            "enabled": True,
            "autoStart": False,
            "forcedStart": False,
            "downloadFolder": None,
            "extractPassword": None,
            "priority": "DEFAULT",
            "comment": f"NSWGame Downloader - {package_name}"
        }
        
        # Add DirectHTTP properties if we have cookies/headers
        if cookies or headers:
            # Create DirectHTTP links with properties
            directhttp_links = []
            for link in links:
                directhttp_link = f"directhttp://{link}"
                directhttp_links.append(directhttp_link)
            
            crawljob_data["text"] = "\n".join(directhttp_links)
            
            # Store cookies and headers as properties
            # JD2 will apply these to DirectHTTP plugin
            if cookies:
                crawljob_data["COOKIES"] = cookies
                logger.debug(f"Added {len(cookies)} characters of cookies to crawljob")
            
            if headers:
                crawljob_data["customHeader"] = headers
                logger.debug(f"Added {len(headers)} custom headers to crawljob")
        
        # Write crawljob file
        with open(crawljob_file, 'w', encoding='utf-8') as f:
            json.dump(crawljob_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved {len(links)} links to JD2 crawljob: {crawljob_file}")
        
        # Try to open the folder
        try:
            if os.name == 'nt':  # Windows
                os.startfile(str(watch_folder))
            else:  # Linux/Mac
                os.system(f"xdg-open '{watch_folder}'")
            logger.debug("Opened folder watch directory in file manager")
        except Exception as e:
            logger.warning(f"Could not open folder: {e}")


class HealthCheckWorker(QThread):
    """Worker thread for health checks of services."""
    
    # Signals
    health_check_completed = pyqtSignal(dict)
    
    def __init__(self, clients: dict):
        """
        Initialize health check worker.
        
        Args:
            clients: Dictionary of service clients {name: client}
        """
        super().__init__()
        self.clients = clients
        self._is_running = True
    
    def run(self):
        """Execute health checks."""
        try:
            results = {}
            
            for name, client in self.clients.items():
                if not self._is_running:
                    break
                
                if hasattr(client, 'health_check'):
                    try:
                        results[name] = client.health_check()
                    except Exception as e:
                        logger.warning(f"Health check failed for {name}: {e}")
                        results[name] = False
            
            if self._is_running:
                self.health_check_completed.emit(results)
        
        except Exception as e:
            logger.error(f"Health check worker error: {e}")
            if self._is_running:
                self.health_check_completed.emit({})
    
    def stop(self):
        """Stop the worker thread gracefully."""
        self._is_running = False
        self.wait()


class GameDetailsWorker(QThread):
    """Worker thread for fetching game details."""
    
    # Signals
    details_loaded = pyqtSignal(object)  # Emits Game object
    details_failed = pyqtSignal(str)  # Emits error message
    
    def __init__(self, scraper: NSWGameScraper, game_url: str):
        """
        Initialize game details worker.
        
        Args:
            scraper: NSWGameScraper instance
            game_url: URL to game page
        """
        super().__init__()
        self.scraper = scraper
        self.game_url = game_url
    
    def run(self):
        """Execute game details fetching."""
        try:
            logger.debug(f"Fetching game details from: {self.game_url}")
            game = self.scraper.get_game_details(self.game_url)
            
            if game:
                logger.info(f"Game details loaded: {game.title} ({len(game.links)} links)")
                self.details_loaded.emit(game)
            else:
                self.details_failed.emit("Failed to parse game details")
        
        except Exception as e:
            logger.error(f"Game details worker error: {e}")
            self.details_failed.emit(str(e))

