"""JDownloader2 service client."""

import requests
import hashlib
import json
from typing import Optional, Dict, Any, List
from app.utils import logger, JDownloaderException, TimeoutException, NetworkException

# Optional My.JDownloader cloud API support via official library
try:
    from myjdapi import Myjdapi  # library may spell class as Myjdapi
except Exception:
    Myjdapi = None


class JDownloaderClient:
    """Client for JDownloader2 API (Local REST API and MyJDownloader)."""
    
    def __init__(self, email: str, password: str, local_url: str = "http://localhost:3128", device_name: Optional[str] = None):
        """
        Initialize JDownloader2 client.
        
        Args:
            email: MyJDownloader account email (optional, for cloud API)
            password: MyJDownloader account password (optional, for cloud API)
            local_url: URL for local REST API (default: http://localhost:3128)
        """
        self.email = email
        self.password = password
        self.api_url = "https://api.jdownloader.org"
        self.local_api_url = local_url.rstrip("/")
        self.timeout = 30
        self.device_name = device_name or "NSWGameScraper"
        self.device_id = None
        self.session_token = None
        self.login_token = None
        self.use_local_api = False
        # My.JDownloader client
        self._myjd = None
        if Myjdapi and self.email and self.password:
            try:
                self._myjd = Myjdapi()
                logger.debug("myjdapi library available; cloud API will be used when local API is unavailable")
            except Exception as e:
                logger.warning(f"Failed to initialize myjdapi: {e}")
        
        logger.info(f"JDownloader2 client initialized (local API: {self.local_api_url})")
    
    def health_check(self) -> bool:
        """
        Check if JDownloader2 service is available (tries local API first).
        
        Returns:
            True if service is available, False otherwise
        """
        # Try local API first
        try:
            response = requests.get(
                f"{self.local_api_url}/",
                timeout=2
            )
            if response.status_code in [200, 204]:
                logger.debug("JDownloader2 local API is available")
                self.use_local_api = True
                return True
        except Exception:
            logger.debug("Local JDownloader2 API not available, trying cloud API")
        
        # Fallback to cloud API (via myjdapi if configured)
        if self._myjd:
            try:
                self._myjd.connect(self.email, self.password)
                devices = self._myjd.list_devices()
                if devices:
                    logger.debug(f"My.JDownloader devices available: {len(devices)}")
                    return True
                logger.warning("My.JDownloader login succeeded but no devices found")
                return False
            except Exception as e:
                logger.warning(f"My.JDownloader health check failed: {e}")
                return False
        else:
            logger.debug("myjdapi not configured; cloud health check skipped")
            return False
    
    def _hash_password(self, password: str, salt: str) -> str:
        """
        Hash password using JDownloader2 algorithm.
        
        Args:
            password: Password to hash
            salt: Salt value
            
        Returns:
            Hashed password
        """
        combined = salt + password
        return hashlib.sha256(combined.encode()).hexdigest()
    
    def authenticate(self) -> bool:
        """Authenticate via myjdapi (cloud)."""
        if not self._myjd:
            raise JDownloaderException("myjdapi not installed or credentials missing")
        try:
            self._myjd.connect(self.email, self.password)
            logger.debug("Authenticated with My.JDownloader")
            return True
        except Exception as e:
            raise JDownloaderException(f"My.JDownloader authentication failed: {e}")
    
    def add_links(self, links: List[str], package_name: str = "Games", 
                  cookies: Optional[str] = None, headers: Optional[List[List[str]]] = None) -> bool:
        """
        Add download links to JDownloader2 (tries local API first).
        
        Args:
            links: List of URLs to download
            package_name: Package name for organizing downloads
            cookies: Optional cookie string for DirectHTTP
            headers: Optional list of headers for DirectHTTP
            
        Returns:
            True if successful, False otherwise
            
        Raises:
            JDownloaderException: If adding links fails
        """
        # Try local API first if available
        if self.use_local_api or self._check_local_api():
            try:
                logger.debug("Attempting to add links via local API")
                return self._add_links_local(links, package_name, cookies, headers)
            except Exception as local_error:
                logger.warning(f"Local API failed: {local_error}, trying cloud API")
        else:
            logger.debug("Local API not available, using cloud API")
        
        # Fallback to cloud API
        return self._add_links_cloud(links, package_name, cookies, headers)
    
    def _check_local_api(self) -> bool:
        """Check if local API is available."""
        try:
            logger.debug(f"Checking local JDownloader2 API at: {self.local_api_url}")
            response = requests.get(f"{self.local_api_url}/", timeout=2)
            self.use_local_api = response.status_code in [200, 204]
            if self.use_local_api:
                logger.debug("Local JDownloader2 API is available and will be used")
            else:
                logger.warning(f"Local API responded with status {response.status_code}")
            return self.use_local_api
        except requests.exceptions.ConnectionError as e:
            logger.warning(f"Local API connection failed: {e}")
            self.use_local_api = False
            return False
        except Exception as e:
            logger.warning(f"Local API check failed: {e}")
            self.use_local_api = False
            return False
    
    def _add_links_local(self, links: List[str], package_name: str,
                         cookies: Optional[str] = None, 
                         headers: Optional[List[List[str]]] = None) -> bool:
        """
        Add links using local JDownloader2 REST API.
        
        Args:
            links: List of URLs
            package_name: Package name
            cookies: Optional cookies string
            headers: Optional headers list
            
        Returns:
            True if successful
        """
        logger.debug(f"Adding {len(links)} links via local API")
        
        # Build linkgrabber request
        payload = {
            "packageName": package_name,
            "links": "\n".join(links),
            "autostart": False,
            "priority": "DEFAULT"
        }
        
        # If we have DirectHTTP links with cookies/headers, add properties
        if cookies or headers:
            # For DirectHTTP links, add download properties
            payload["downloadPassword"] = None
            payload["extractPassword"] = None
            
            # Note: Local API might not support direct property injection
            # DirectHTTP plugin will need to extract from URL or we use linkgrabber API
            logger.debug("Adding links with Cloudflare cookies via local API")
        
        try:
            # Use linkgrabber/addLinks endpoint
            response = requests.post(
                f"{self.local_api_url}/linkgrabberv2/addLinks",
                json=payload,
                timeout=self.timeout
            )
            
            response.raise_for_status()
            result = response.json()
            
            logger.debug(f"Local API response: {result}")
            logger.info(f"Successfully added {len(links)} links to JDownloader2 (local API)")
            return True
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Local API request failed: {e}")
            raise JDownloaderException(f"Local API failed: {e}")
    
    def _add_links_cloud(self, links: List[str], package_name: str,
                         cookies: Optional[str] = None,
                         headers: Optional[Dict[str, str]] = None) -> bool:
        """Add links using My.JDownloader cloud API via myjdapi.
        
        Note: My.JDownloader API doesn't support passing cookies/headers directly.
        Links should be added as regular HTTPS URLs and JDownloader will use DirectHTTP plugin
        for direct download links. For Cloudflare-protected sites, cookies must be configured
        in JDownloader's DirectHTTP plugin settings beforehand.
        """
        if not self._myjd:
            raise JDownloaderException("myjdapi not installed or credentials missing")
        # Ensure we are authenticated
        self.authenticate()
        try:
            devices = self._myjd.list_devices()
            if not devices:
                raise JDownloaderException("No My.JDownloader devices found")
            
            logger.debug(f"Found {len(devices)} device(s)")
            
            # Select device by name or use first
            target_device = None
            if self.device_name:
                for d in devices:
                    if d.get('name') == self.device_name:
                        target_device = d
                        break
            
            if not target_device:
                target_device = devices[0]
            
            device_id = target_device.get('id')
            device_name = target_device.get('name', 'unknown')
            logger.debug(f"Using device: {device_name} (ID: {device_id}) for cloud API")

            # Get device proxy object and call action method
            device_proxy = self._myjd.get_device(device_id=device_id)
            
            # Prepare link data for API - must be newline-separated in single request
            payload = [{
                "links": "\n".join(links),
                "packageName": package_name
            }]
            
            # Call /linkgrabberv2/addLinks via the device action method
            result = device_proxy.action(
                path="/linkgrabberv2/addLinks",
                params=payload,
                http_action='POST'
            )
            
            logger.info(f"Successfully added {len(links)} links via My.JDownloader cloud API")
            logger.debug(f"API response: {result}")
            return True
        
        except JDownloaderException:
            raise
        except Exception as e:
            raise JDownloaderException(f"Cloud API failed: {e}")
    
    def get_device_list(self) -> List[Dict[str, Any]]:
        """
        Get list of connected devices.
        
        Returns:
            List of device information
        """
        if not self.login_token or not self.session_token:
            logger.warning("Not authenticated, cannot get device list")
            return []
        
        try:
            devices_url = f"{self.api_url}/my/listdevices"
            
            headers = {
                "X-Sessiontoken": self.session_token,
                "X-Logintoken": self.login_token
            }
            
            response = requests.post(
                devices_url,
                json={},
                headers=headers,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            result = response.json()
            devices = result.get("data", {}).get("list", [])
            logger.debug(f"Retrieved {len(devices)} devices")
            return devices
        
        except Exception as e:
            logger.error(f"Failed to get device list: {e}")
            return []
    
    def test_connection(self) -> bool:
        """
        Test connection and authentication with JDownloader2.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            self.authenticate()
            logger.info("Successfully connected to JDownloader2")
            return True
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False
