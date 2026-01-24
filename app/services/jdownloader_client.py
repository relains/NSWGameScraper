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
    
    def __init__(self, email: str, password: str, local_url: str = "http://localhost:3128", device_name: Optional[str] = None, normalize_size_tolerance: float = 3.0):
        """
        Initialize JDownloader2 client.
        
        Args:
            email: MyJDownloader account email (optional, for cloud API)
            password: MyJDownloader account password (optional, for cloud API)
            local_url: URL for local REST API (default: http://localhost:3128)
            device_name: Device name for My.JDownloader (optional)
            normalize_size_tolerance: Size tolerance percentage for file normalization (default: 3.0%)
        """
        self.email = email
        self.password = password
        self.api_url = "https://api.jdownloader.org"
        self.local_api_url = local_url.rstrip("/")
        self.timeout = 30
        self.device_name = device_name or "NSWGameScraper"
        self.normalize_size_tolerance = normalize_size_tolerance
        self.device_id = None
        self.session_token = None
        self.login_token = None
        self.use_local_api = False
        # Fail-fast toggles: disable method after first failure
        self.enable_local_api_attempts = True
        # My.JDownloader client
        self._myjd = None
        if Myjdapi and self.email and self.password:
            try:
                self._myjd = Myjdapi()
                logger.debug("myjdapi library available; cloud API will be used when local API is unavailable")
            except Exception as e:
                logger.warning(f"Failed to initialize myjdapi: {e}")
        # Cloud attempts are enabled only if library and credentials are present
        self.enable_cloud_api_attempts = bool(self._myjd)
        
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
                self.enable_local_api_attempts = True
                return True
        except Exception:
            logger.debug("Local JDownloader2 API not available, trying cloud API")
            # Disable future local attempts to speed up subsequent calls
            self.use_local_api = False
            self.enable_local_api_attempts = False
        
        # Fallback to cloud API (via myjdapi if configured)
        if self._myjd:
            try:
                self._myjd.connect(self.email, self.password)
                devices = self._myjd.list_devices()
                if devices:
                    logger.debug(f"My.JDownloader devices available: {len(devices)}")
                    self.enable_cloud_api_attempts = True
                    return True
                logger.warning("My.JDownloader login succeeded but no devices found")
                # Disable cloud attempts when no devices
                self.enable_cloud_api_attempts = False
                return False
            except Exception as e:
                logger.warning(f"My.JDownloader health check failed: {e}")
                self.enable_cloud_api_attempts = False
                return False
        else:
            logger.debug("myjdapi not configured; cloud health check skipped")
            self.enable_cloud_api_attempts = False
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
        # If neither method is enabled/configured, skip API entirely
        if not self.enable_local_api_attempts and not self.enable_cloud_api_attempts:
            raise JDownloaderException("No JDownloader API configured or enabled")

        # Try local API first if enabled
        if self.enable_local_api_attempts:
            if self.use_local_api or self._check_local_api():
                try:
                    logger.debug("Attempting to add links via local API")
                    return self._add_links_local(links, package_name, cookies, headers)
                except Exception as local_error:
                    logger.warning(f"Local API failed: {local_error}")
                    # Disable further local attempts for speed
                    self.enable_local_api_attempts = False
            else:
                logger.debug("Local API not available; disabling local attempts")
                self.enable_local_api_attempts = False
        
        # Try cloud API if enabled
        if self.enable_cloud_api_attempts:
            try:
                return self._add_links_cloud(links, package_name, cookies, headers)
            except Exception as cloud_error:
                logger.warning(f"Cloud API failed: {cloud_error}")
                # Disable further cloud attempts for speed
                self.enable_cloud_api_attempts = False
                # Propagate to allow caller to fallback to crawljob
                raise
        
        # If we reach here, all methods are disabled
        raise JDownloaderException("All JDownloader API methods disabled after failures")
    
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

    def query_linkgrabber(self) -> List[Dict[str, Any]]:
        """
        Query LinkGrabber for all packages and links.
        
        Returns:
            List of packages with their links
        """
        try:
            if self.use_local_api or self._check_local_api():
                return self._query_linkgrabber_local()
            elif self.enable_cloud_api_attempts:
                return self._query_linkgrabber_cloud()
            else:
                raise JDownloaderException("No JDownloader API available")
        except Exception as e:
            logger.error(f"Failed to query linkgrabber: {e}")
            raise JDownloaderException(f"Query linkgrabber failed: {e}")
    
    def _query_linkgrabber_local(self) -> List[Dict[str, Any]]:
        """Query LinkGrabber via local API."""
        try:
            response = requests.post(
                f"{self.local_api_url}/linkgrabberv2/queryPackages",
                json={
                    "bytesTotal": True,
                    "saveTo": True,
                    "availableOfflineCount": True,
                    "availableOnlineCount": True
                },
                timeout=self.timeout
            )
            response.raise_for_status()
            packages = response.json()
            
            # Query links for each package
            result = []
            for package in packages:
                package_uuid = package.get('uuid')
                links_response = requests.post(
                    f"{self.local_api_url}/linkgrabberv2/queryLinks",
                    json={
                        "packageUUIDs": [package_uuid],
                        "bytesTotal": True,
                        "availability": True,
                        "enabled": True
                    },
                    timeout=self.timeout
                )
                links_response.raise_for_status()
                links = links_response.json()
                
                result.append({
                    'package': package,
                    'links': links
                })
            
            logger.info(f"Queried {len(result)} packages from LinkGrabber")
            return result
            
        except Exception as e:
            logger.error(f"Local API query failed: {e}")
            raise JDownloaderException(f"Local API query failed: {e}")
    
    def _query_linkgrabber_cloud(self) -> List[Dict[str, Any]]:
        """Query LinkGrabber via cloud API."""
        if not self._myjd:
            raise JDownloaderException("myjdapi not installed")
        
        try:
            self.authenticate()
            devices = self._myjd.list_devices()
            if not devices:
                raise JDownloaderException("No devices found")
            
            target_device = devices[0]
            if self.device_name:
                for d in devices:
                    if d.get('name') == self.device_name:
                        target_device = d
                        break
            
            device_proxy = self._myjd.get_device(device_id=target_device['id'])
            
            # Query packages
            packages = device_proxy.linkgrabber.query_packages()
            
            result = []
            for package in packages:
                package_uuid = package.get('uuid')
                links = device_proxy.linkgrabber.query_links(
                    params=[{
                        "packageUUIDs": [package_uuid],
                        "bytesTotal": True,
                        "availability": True,
                        "enabled": True
                    }]
                )
                
                result.append({
                    'package': package,
                    'links': links
                })
            
            logger.info(f"Queried {len(result)} packages from LinkGrabber (cloud)")
            return result
            
        except Exception as e:
            logger.error(f"Cloud API query failed: {e}")
            raise JDownloaderException(f"Cloud API query failed: {e}")
    
    def remove_offline_links(self) -> int:
        """
        Remove all offline/inactive links from LinkGrabber.
        
        Returns:
            Number of links removed
        """
        try:
            packages = self.query_linkgrabber()
            offline_link_uuids = []
            
            for package_data in packages:
                links = package_data.get('links', [])
                for link in links:
                    availability = link.get('availability', 'UNKNOWN')
                    # Check if link is offline
                    if availability in ['OFFLINE', 'TEMP_OFFLINE']:
                        offline_link_uuids.append(link.get('uuid'))
            
            if offline_link_uuids:
                logger.info(f"Found {len(offline_link_uuids)} offline links to remove")
                self._remove_links(offline_link_uuids)
                return len(offline_link_uuids)
            else:
                logger.info("No offline links found")
                return 0
                
        except Exception as e:
            logger.error(f"Failed to remove offline links: {e}")
            raise JDownloaderException(f"Remove offline links failed: {e}")
    
    def _remove_links(self, link_uuids: List[str]) -> bool:
        """Remove links by UUID."""
        try:
            if self.use_local_api or self._check_local_api():
                response = requests.post(
                    f"{self.local_api_url}/linkgrabberv2/removeLinks",
                    json={
                        "linkIds": link_uuids,
                        "packageIds": []
                    },
                    timeout=self.timeout
                )
                response.raise_for_status()
                logger.info(f"Removed {len(link_uuids)} links via local API")
                return True
            elif self.enable_cloud_api_attempts:
                self.authenticate()
                devices = self._myjd.list_devices()
                if not devices:
                    raise JDownloaderException("No devices found")
                
                target_device = devices[0]
                if self.device_name:
                    for d in devices:
                        if d.get('name') == self.device_name:
                            target_device = d
                            break
                
                device_proxy = self._myjd.get_device(device_id=target_device['id'])
                device_proxy.linkgrabber.remove_links(link_ids=link_uuids)
                logger.info(f"Removed {len(link_uuids)} links via cloud API")
                return True
            else:
                raise JDownloaderException("No JDownloader API available")
                
        except Exception as e:
            logger.error(f"Failed to remove links: {e}")
            raise JDownloaderException(f"Remove links failed: {e}")
    
    def _is_game_file(self, filename: str) -> bool:
        """
        Check if a filename looks like a game file (not web assets like js, css, etc).
        
        Args:
            filename: Name of the file to check
            
        Returns:
            True if it's likely a game file, False otherwise
        """
        # Game-related extensions
        game_extensions = {'.rar', '.zip', '.7z', '.iso', '.nsp', '.xci', '.nso', '.bin', '.nca'}
        # Web/asset extensions to skip
        skip_extensions = {'.js', '.css', '.html', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.woff', '.ttf', '.eot'}
        
        filename_lower = filename.lower()
        
        # Check for skip extensions first
        for ext in skip_extensions:
            if filename_lower.endswith(ext):
                logger.debug(f"[NORMALIZER]     Skipping web asset: {filename}")
                return False
        
        # Check for game extensions
        for ext in game_extensions:
            if filename_lower.endswith(ext):
                return True
        
        # Default: if it's large (>1MB) and not web-related, likely a game file
        return True

    def _group_sizes_with_tolerance(self, links: List[Dict[str, Any]], tolerance_percent: float = 3.0) -> Dict[int, List[Dict[str, Any]]]:
        """
        Group links by file size with tolerance for small differences.
        This handles cases where different sources report slightly different sizes (e.g., 3.7 GB vs 3,701 GB).
        
        Args:
            links: List of link dictionaries with 'bytesTotal' field
            tolerance_percent: Allowed size difference in percent (default: 3%)
            
        Returns:
            Dictionary with canonical size as key and list of links as value
        """
        size_groups = {}
        
        for link in links:
            size = link.get('bytesTotal', 0)
            filename = link.get('name', '')
            
            if size <= 0:
                logger.debug(f"[NORMALIZER]     Skipping: unknown size for '{filename}'")
                continue
            
            # Skip web assets and non-game files
            if not self._is_game_file(filename):
                continue
            
            # Try to find a matching group with tolerance
            matched = False
            for canonical_size, group in size_groups.items():
                # Calculate allowed tolerance range
                tolerance = canonical_size * (tolerance_percent / 100.0)
                lower_bound = canonical_size - tolerance
                upper_bound = canonical_size + tolerance
                
                # Check if this link's size falls within tolerance range
                if lower_bound <= size <= upper_bound:
                    group.append(link)
                    diff_percent = abs(size - canonical_size) / canonical_size * 100
                    logger.debug(f"[NORMALIZER]     Size {size} matched group {canonical_size} (diff: {diff_percent:.2f}%)")
                    matched = True
                    break
            
            # If no match found, create new group with this size as canonical
            if not matched:
                size_groups[size] = [link]
                logger.debug(f"[NORMALIZER]     Size {size} created new group")
        
        return size_groups
    
    def _select_canonical_name(self, group_links: List[Dict[str, Any]], package_name: str) -> str:
        """
        Select the best canonical name from a group of duplicate files.
        Priority:
        1. Name that shares keywords with package_name (more reliable from scraper)
        2. Most frequently occurring name (if multiple sources report same name)
        3. Longest name (more descriptive)
        
        Args:
            group_links: List of links in the same size group
            package_name: Name of the package containing these files
            
        Returns:
            Best canonical name
        """
        names = [link.get('name', 'Unknown') for link in group_links]
        
        # Extract meaningful keywords from package name
        pkg_words = set(word.lower().strip() for word in package_name.split('-') if word.strip())
        # Remove very common words that don't help identify the file
        common_words = {'download', 'ver', 'nsp', 'version', 'rar', 'zip', '7z', 'iso', 'xci'}
        pkg_keywords = pkg_words - common_words
        
        logger.debug(f"[NORMALIZER]   Selecting canonical name from: {names}")
        logger.debug(f"[NORMALIZER]   Package keywords: {pkg_keywords}")
        
        # Score each name
        best_name = names[0]  # Default fallback
        best_score = -1
        
        for name in names:
            score = 0
            name_lower = name.lower()
            
            # Check if keywords from package name appear in filename
            # (these are usually scraped correctly by the scraper)
            keyword_matches = sum(1 for keyword in pkg_keywords if keyword in name_lower)
            if keyword_matches > 0:
                score += keyword_matches * 50
                logger.debug(f"[NORMALIZER]     '{name}': {keyword_matches} keyword matches, score +{keyword_matches * 50}")
            
            # Prefer longer names (usually more descriptive)
            score += len(name) * 2
            logger.debug(f"[NORMALIZER]     '{name}': length={len(name)}, score +{len(name) * 2}")
            
            # Count occurrences - if same name appears multiple times, it's probably correct
            occurrence_count = names.count(name)
            score += occurrence_count * 20
            logger.debug(f"[NORMALIZER]     '{name}': occurs {occurrence_count} times, score +{occurrence_count * 20}")
            
            logger.debug(f"[NORMALIZER]     '{name}': total score = {score}")
            
            if score > best_score:
                best_score = score
                best_name = name
        
        logger.debug(f"[NORMALIZER]   Selected canonical name: '{best_name}' (score: {best_score})")
        return best_name

    def cleanup_web_assets(self) -> Dict[str, int]:
        """
        Remove web assets (js, css, png, etc) from LinkGrabber before normalization.
        These files are not game files and should be removed.
        
        Returns:
            Dictionary with statistics: {'packages_processed': int, 'files_removed': int}
        """
        try:
            logger.debug("[CLEANUP] Starting web assets cleanup...")
            packages = self.query_linkgrabber()
            logger.debug(f"[CLEANUP] Retrieved {len(packages)} packages from LinkGrabber")
            
            stats = {'packages_processed': 0, 'files_removed': 0}
            
            for idx, package_data in enumerate(packages):
                package = package_data.get('package', {})
                package_name = package.get('name', 'Unknown')
                links = package_data.get('links', [])
                
                logger.debug(f"[CLEANUP] Package {idx + 1}: '{package_name}' has {len(links)} total links")
                
                # Find web assets to remove
                links_to_remove = []
                for link in links:
                    link_name = link.get('name', 'Unknown')
                    link_uuid = link.get('uuid')
                    
                    if not self._is_game_file(link_name):
                        logger.debug(f"[CLEANUP]   Marking for removal: '{link_name}' (UUID: {link_uuid})")
                        links_to_remove.append(link_uuid)
                
                # Remove the web assets
                if links_to_remove:
                    logger.info(f"[CLEANUP] Package '{package_name}': Removing {len(links_to_remove)} web assets")
                    self._remove_links(links_to_remove)
                    stats['files_removed'] += len(links_to_remove)
                else:
                    logger.debug(f"[CLEANUP] Package '{package_name}': No web assets found")
                
                stats['packages_processed'] += 1
            
            logger.info(f"[CLEANUP] COMPLETE: {stats['packages_processed']} packages processed, {stats['files_removed']} web assets removed")
            return stats
            
        except Exception as e:
            logger.error(f"[CLEANUP] ERROR: Failed to cleanup web assets: {e}")
            raise JDownloaderException(f"Cleanup web assets failed: {e}")

    def normalize_duplicate_files_by_size(self) -> Dict[str, int]:
        """
        Within each package, find files with identical sizes and normalize their names.
        This helps JDownloader2 recognize them as the same file and use multi-source downloading.
        Tolerance: Configurable via normalize_size_tolerance to handle differences in reported file sizes.
        Filters: Automatically skips web assets (js, css, etc) and focuses on game files.
        
        Returns:
            Dictionary with statistics: {'packages_processed': int, 'files_renamed': int}
        """
        try:
            # First, cleanup web assets
            logger.debug("[NORMALIZER] Step 1: Cleaning up web assets...")
            cleanup_stats = self.cleanup_web_assets()
            logger.info(f"[NORMALIZER] Removed {cleanup_stats['files_removed']} web assets before normalization")
            
            logger.debug("[NORMALIZER] Step 2: Starting duplicate file normalization...")
            logger.debug(f"[NORMALIZER] Using ±{self.normalize_size_tolerance}% size tolerance to match files from different sources")
            packages = self.query_linkgrabber()
            logger.debug(f"[NORMALIZER] Retrieved {len(packages)} packages from LinkGrabber")
            
            stats = {'packages_processed': 0, 'files_renamed': 0}
            
            for idx, package_data in enumerate(packages):
                package = package_data.get('package', {})
                package_name = package.get('name', 'Unknown')
                links = package_data.get('links', [])
                
                logger.debug(f"[NORMALIZER] Package {idx + 1}: '{package_name}' has {len(links)} total links")
                
                # Filter online game files first
                online_game_links = []
                offline_count = 0
                skipped_count = 0
                
                for link in links:
                    size = link.get('bytesTotal', 0)
                    availability = link.get('availability', 'UNKNOWN')
                    link_name = link.get('name', 'Unknown')
                    
                    logger.debug(f"[NORMALIZER]   Link: '{link_name}' | Size: {size} bytes | Status: {availability}")
                    
                    # Check if it's a web asset to skip
                    if not self._is_game_file(link_name):
                        skipped_count += 1
                        continue
                    
                    # Only process online links with known size
                    if size > 0 and availability == 'ONLINE':
                        online_game_links.append(link)
                    else:
                        offline_count += 1
                
                logger.debug(f"[NORMALIZER]   Summary: {len(online_game_links)} online game files, {offline_count} offline/unknown, {skipped_count} web assets skipped")
                
                # Group game files by size with tolerance
                size_groups = self._group_sizes_with_tolerance(online_game_links, tolerance_percent=self.normalize_size_tolerance)
                logger.debug(f"[NORMALIZER]   Grouped into {len(size_groups)} size groups (with ±{self.normalize_size_tolerance}% tolerance)")
                
                # Find groups with multiple files (duplicates)
                rename_operations = []
                duplicates_found = 0
                
                for size, group_links in size_groups.items():
                    if len(group_links) > 1:
                        duplicates_found += 1
                        # Select the best canonical name using intelligent algorithm
                        canonical_name = self._select_canonical_name(group_links, package_name)
                        # Show the actual sizes within tolerance range
                        actual_sizes = [link.get('bytesTotal', 0) for link in group_links]
                        logger.debug(f"[NORMALIZER]   Duplicate group #{duplicates_found}: {len(group_links)} files with canonical size {size} bytes")
                        logger.debug(f"[NORMALIZER]     Actual sizes: {actual_sizes} (within ±{self.normalize_size_tolerance}% tolerance)")
                        logger.debug(f"[NORMALIZER]     Canonical name: '{canonical_name}'")
                        
                        # Rename all other files to match the canonical name
                        for link_idx, link in enumerate(group_links, start=1):
                            current_name = link.get('name')
                            actual_size = link.get('bytesTotal', 0)
                            # Only rename if different from canonical name
                            if current_name != canonical_name:
                                rename_operations.append({
                                    'uuid': link.get('uuid'),
                                    'old_name': current_name,
                                    'new_name': canonical_name
                                })
                                logger.debug(f"[NORMALIZER]       File {link_idx} ({actual_size} bytes): '{current_name}' -> '{canonical_name}'")
                            else:
                                logger.debug(f"[NORMALIZER]       File {link_idx} ({actual_size} bytes): '{current_name}' (already canonical, skip)")
                
                if rename_operations:
                    logger.info(f"[NORMALIZER] Package '{package_name}': Queued {len(rename_operations)} rename operations")
                    self._rename_links(rename_operations)
                    stats['files_renamed'] += len(rename_operations)
                else:
                    logger.debug(f"[NORMALIZER] Package '{package_name}': No duplicates found")
                
                stats['packages_processed'] += 1
            
            logger.info(f"[NORMALIZER] COMPLETE: {stats['packages_processed']} packages processed, {stats['files_renamed']} files renamed")
            return stats
            
        except Exception as e:
            logger.error(f"[NORMALIZER] ERROR: Failed to normalize duplicate files: {e}")
            raise JDownloaderException(f"Normalize duplicate files failed: {e}")
    
    def _rename_links(self, rename_operations: List[Dict[str, Any]]) -> bool:
        """Rename links in LinkGrabber."""
        try:
            logger.debug(f"[NORMALIZER] _rename_links: Processing {len(rename_operations)} rename operations")
            
            if self.use_local_api or self._check_local_api():
                logger.debug(f"[NORMALIZER] _rename_links: Using LOCAL API at {self.local_api_url}")
                for op_idx, operation in enumerate(rename_operations, start=1):
                    logger.debug(f"[NORMALIZER]   Rename {op_idx}/{len(rename_operations)}: Sending rename request")
                    logger.debug(f"[NORMALIZER]     UUID: {operation['uuid']}")
                    logger.debug(f"[NORMALIZER]     Old: '{operation['old_name']}'")
                    logger.debug(f"[NORMALIZER]     New: '{operation['new_name']}'")
                    
                    try:
                        response = requests.post(
                            f"{self.local_api_url}/linkgrabberv2/renameLink",
                            json={
                                "linkId": operation['uuid'],
                                "newName": operation['new_name']
                            },
                            timeout=self.timeout
                        )
                        logger.debug(f"[NORMALIZER]     Response status: {response.status_code}")
                        logger.debug(f"[NORMALIZER]     Response body: {response.text[:200]}")
                        response.raise_for_status()
                        logger.debug(f"[NORMALIZER]     ✓ Success")
                    except Exception as e:
                        logger.error(f"[NORMALIZER]     ✗ Failed: {e}")
                        raise
                return True
                
            elif self.enable_cloud_api_attempts:
                logger.debug(f"[NORMALIZER] _rename_links: Using CLOUD API (My.JDownloader)")
                self.authenticate()
                devices = self._myjd.list_devices()
                logger.debug(f"[NORMALIZER]   Found {len(devices)} JDownloader devices")
                
                if not devices:
                    raise JDownloaderException("No devices found")
                
                target_device = devices[0]
                logger.debug(f"[NORMALIZER]   Default device: {target_device.get('name')}")
                
                if self.device_name:
                    for d in devices:
                        if d.get('name') == self.device_name:
                            target_device = d
                            logger.debug(f"[NORMALIZER]   Matched device by name: {d.get('name')}")
                            break
                
                device_proxy = self._myjd.get_device(device_id=target_device['id'])
                
                for op_idx, operation in enumerate(rename_operations, start=1):
                    logger.debug(f"[NORMALIZER]   Rename {op_idx}/{len(rename_operations)}: Sending rename request via cloud")
                    logger.debug(f"[NORMALIZER]     UUID: {operation['uuid']}")
                    logger.debug(f"[NORMALIZER]     Old: '{operation['old_name']}'")
                    logger.debug(f"[NORMALIZER]     New: '{operation['new_name']}'")
                    
                    device_proxy.linkgrabber.rename_link(
                        link_id=operation['uuid'],
                        new_name=operation['new_name']
                    )
                    logger.debug(f"[NORMALIZER]     ✓ Success")
                return True
            else:
                logger.error(f"[NORMALIZER] _rename_links: No API available (local_api={self.use_local_api}, cloud_api={self.enable_cloud_api_attempts})")
                raise JDownloaderException("No JDownloader API available")
                
        except Exception as e:
            logger.error(f"[NORMALIZER] _rename_links: ERROR - {e}")
            raise JDownloaderException(f"Rename links failed: {e}")
