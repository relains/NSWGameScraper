"""FlareSolverr service client."""

import requests
import json
from typing import Optional, Dict, Any, List
from app.utils import logger, FlareSolverrException, TimeoutException, NetworkException
from app.utils.helpers import extract_urls


class FlareSolverrClient:
    """Client for FlareSolverr proxy service."""
    
    def __init__(self, base_url: str = "http://localhost:8191"):
        """
        Initialize FlareSolverr client.
        
        Args:
            base_url: Base URL for FlareSolverr service
        """
        self.base_url = base_url.rstrip("/")
        self.api_endpoint = f"{self.base_url}/v1"
        self.timeout = 60
        self.sessions: Dict[str, str] = {}
        logger.info(f"FlareSolverr client initialized: {self.base_url}")
    
    def health_check(self) -> bool:
        """
        Check if FlareSolverr service is available.
        
        Returns:
            True if service is available, False otherwise
        """
        try:
            response = requests.get(
                f"{self.base_url}/health",
                timeout=5
            )
            status = response.status_code == 200
            if status:
                logger.debug("FlareSolverr health check passed")
            else:
                logger.warning(f"FlareSolverr health check failed: {response.status_code}")
            return status
        except requests.exceptions.ConnectionError:
            logger.error("Could not connect to FlareSolverr service")
            return False
        except Exception as e:
            logger.error(f"FlareSolverr health check error: {e}")
            return False
    
    def create_session(self, session_id: Optional[str] = None) -> str:
        """
        Create a new FlareSolverr session.
        
        Args:
            session_id: Optional custom session ID
            
        Returns:
            Session ID
            
        Raises:
            FlareSolverrException: If session creation fails
        """
        session_id = session_id or f"session_{len(self.sessions)}"
        
        # If session already exists, reuse it
        if session_id in self.sessions:
            logger.debug(f"Reusing existing FlareSolverr session: {session_id}")
            return session_id
        
        try:
            payload = {
                "cmd": "sessions.create",
                "session": session_id
            }
            response = requests.post(
                self.api_endpoint,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            if result.get("success"):
                self.sessions[session_id] = session_id
                logger.debug(f"Created FlareSolverr session: {session_id}")
                return session_id
            else:
                error_msg = result.get('message', 'Unknown error')
                # Handle various success scenarios even if success=false
                if "already exists" in error_msg.lower() or "created successfully" in error_msg.lower():
                    self.sessions[session_id] = session_id
                    logger.debug(f"Session ready for use: {session_id}")
                    return session_id
                raise FlareSolverrException(f"Session creation failed: {error_msg}")
        
        except requests.exceptions.Timeout:
            raise TimeoutException("FlareSolverr session creation timed out")
        except requests.exceptions.ConnectionError:
            raise NetworkException("Could not connect to FlareSolverr service")
        except Exception as e:
            raise FlareSolverrException(f"Session creation error: {e}")
    
    def destroy_session(self, session_id: str) -> bool:
        """
        Destroy a FlareSolverr session.
        
        Args:
            session_id: Session ID to destroy
            
        Returns:
            True if successful, False otherwise
        """
        try:
            payload = {
                "cmd": "sessions.destroy",
                "session": session_id
            }
            response = requests.post(
                self.api_endpoint,
                json=payload,
                timeout=10
            )
            response.raise_for_status()
            
            result = response.json()
            if result.get("success"):
                self.sessions.pop(session_id, None)
                logger.debug(f"Destroyed FlareSolverr session: {session_id}")
                return True
            else:
                logger.warning(f"Failed to destroy session {session_id}: {result.get('message')}")
                return False
        
        except Exception as e:
            logger.error(f"Error destroying session {session_id}: {e}")
            return False
    
    def request_get(
        self,
        url: str,
        session_id: Optional[str] = None,
        max_timeout: int = 60000
    ) -> Dict[str, Any]:
        """
        Make a GET request through FlareSolverr proxy.
        
        Args:
            url: URL to request
            session_id: Optional session ID for persistent cookies
            max_timeout: Maximum timeout in milliseconds
            
        Returns:
            Response data containing HTML, cookies, headers
            
        Raises:
            FlareSolverrException: If request fails
            TimeoutException: If request times out
        """
        try:
            # Create session if not provided
            if not session_id:
                session_id = self.create_session()
            
            payload = {
                "cmd": "request.get",
                "url": url,
                "session": session_id,
                "maxTimeout": max_timeout
            }
            
            logger.debug(f"Requesting URL through FlareSolverr: {url}")
            response = requests.post(
                self.api_endpoint,
                json=payload,
                timeout=max_timeout / 1000 + 10  # Add buffer to server timeout
            )
            response.raise_for_status()
            
            result = response.json()
            if result.get("success"):
                logger.debug(f"Successfully fetched URL: {url}")
                return result
            else:
                error_msg = result.get("message", "Unknown error")
                # "Challenge not detected" means the page doesn't have Cloudflare protection
                # This is not a real error - we can still use the response
                if "challenge not detected" in error_msg.lower():
                    logger.debug(f"No Cloudflare challenge detected on {url}, using response")
                    return result  # Return the response anyway as the page loaded successfully
                raise FlareSolverrException(f"Request failed: {error_msg}")
        
        except requests.exceptions.Timeout:
            raise TimeoutException(f"Request to {url} timed out")
        except requests.exceptions.ConnectionError:
            raise NetworkException("Could not connect to FlareSolverr service")
        except Exception as e:
            if isinstance(e, (FlareSolverrException, TimeoutException, NetworkException)):
                raise
            raise FlareSolverrException(f"Request error: {e}")
    
    def extract_links_from_response(self, response: Dict[str, Any]) -> List[str]:
        """
        Extract download links from FlareSolverr response.
        
        Args:
            response: FlareSolverr response dictionary
            
        Returns:
            List of extracted URLs
        """
        html = response.get("solution", {}).get("response", "")
        links = extract_urls(html)
        logger.debug(f"Extracted {len(links)} links from response")
        return links
    
    def cleanup_sessions(self) -> int:
        """
        Clean up all active sessions.
        
        Returns:
            Number of sessions destroyed
        """
        destroyed = 0
        for session_id in list(self.sessions.keys()):
            if self.destroy_session(session_id):
                destroyed += 1
        return destroyed
