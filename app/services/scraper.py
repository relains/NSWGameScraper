"""Web scraper for nswgame.com."""

import re
import requests
from bs4 import BeautifulSoup
from typing import List, Optional, Dict, Any
from app.models import Game, GameLink, GameCategory, ScraperResult
from app.services.flaresolverr_client import FlareSolverrClient
from app.utils import logger, ScraperException


class NSWGameScraper:
    """Scraper for games from nswgame.com."""
    
    def __init__(self, flaresolverr_client: Optional[FlareSolverrClient] = None):
        """
        Initialize scraper.
        
        Args:
            flaresolverr_client: FlareSolverrClient instance for Captcha bypass (optional)
        """
        self.base_url = "https://nswgame.com"
        self.flaresolverr = flaresolverr_client
        if self.flaresolverr:
            logger.info("NSWGame scraper initialized with FlareSolverr")
        else:
            logger.warning("NSWGame scraper initialized WITHOUT FlareSolverr - direct requests will be used")
    
    def search(self, query: str) -> ScraperResult:
        """
        Search for games on nswgame.com.
        
        Args:
            query: Search query
            
        Returns:
            ScraperResult containing found games
        """
        try:
            logger.info(f"Searching nswgame.com for: {query}")
            
            # Build search URL
            search_url = f"{self.base_url}/?s={query.replace(' ', '+')}"
            
            # Fetch page - use FlareSolverr if available, otherwise direct request
            if self.flaresolverr:
                html = self._fetch_with_flaresolverr(search_url)
            else:
                html = self._fetch_direct(search_url)
            
            if not html:
                raise ScraperException("No HTML response received")
            
            # Parse HTML
            soup = BeautifulSoup(html, "html.parser")
            games = self._parse_search_results(soup)
            
            logger.info(f"Found {len(games)} games for query: {query}")
            
            return ScraperResult(
                games=games,
                total_found=len(games),
                search_query=query
            )
        
        except ScraperException:
            raise
        except Exception as e:
            logger.error(f"Search error: {e}")
            return ScraperResult(
                games=[],
                total_found=0,
                search_query=query,
                error=str(e)
            )
    
    def _fetch_with_flaresolverr(self, url: str) -> str:
        """Fetch page using FlareSolverr."""
        response = self.flaresolverr.request_get(url)
        
        # Check if response is valid (success=true OR challenge not detected)
        success = response.get("success")
        message = response.get("message", "")
        
        if not success and "challenge not detected" not in message.lower():
            raise ScraperException(f"Failed to fetch page: {message}")
        
        # Extract HTML - handle both cases: with and without challenge
        solution = response.get("solution", {})
        html = solution.get("response", "")
        
        if not html:
            # Try to get response directly if no solution
            html = response.get("response", "")
        
        return html
    
    def _fetch_direct(self, url: str) -> str:
        """Fetch page using direct HTTP request (without FlareSolverr)."""
        logger.warning("Fetching without FlareSolverr - may fail if Cloudflare protection is active")
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        return response.text
    
    def _parse_search_results(self, soup: BeautifulSoup) -> List[Game]:
        """
        Parse search results from HTML.
        
        Args:
            soup: BeautifulSoup object of search results page
            
        Returns:
            List of Game objects
        """
        games = []
        
        # Look for game items (CSS selectors may vary - adjust based on actual HTML)
        game_elements = soup.find_all("article", class_=["post", "game-post"])
        
        if not game_elements:
            # Try alternative selectors
            game_elements = soup.find_all("div", class_=["post", "item", "game"])
        
        logger.debug(f"Found {len(game_elements)} game elements")
        
        for element in game_elements:
            try:
                game = self._parse_game_element(element)
                if game:
                    games.append(game)
            except Exception as e:
                logger.debug(f"Error parsing game element: {e}")
                continue
        
        return games
    
    def _parse_game_element(self, element) -> Optional[Game]:
        """
        Parse individual game element from search results.
        
        Args:
            element: BeautifulSoup element representing a game
            
        Returns:
            Game object or None if parsing fails
        """
        try:
            # Extract title
            title_elem = element.find("h2", class_="post-title") or element.find("a", class_="post-link")
            if not title_elem:
                title_elem = element.find("h3") or element.find("h2") or element.find("a")
            
            if not title_elem:
                return None
            
            title = title_elem.get_text(strip=True)
            
            # Extract game ID from URL
            link_elem = element.find("a", href=True)
            game_url = link_elem.get("href", "") if link_elem else ""
            game_id = self._extract_game_id(game_url)
            
            # Extract cover image
            img_elem = element.find("img")
            cover_url = img_elem.get("src", "") if img_elem else ""
            
            # Extract description
            desc_elem = element.find("div", class_=["excerpt", "summary"]) or element.find("p")
            description = desc_elem.get_text(strip=True) if desc_elem else ""
            
            # Determine category from page or other indicators
            category = self._determine_category(element)
            
            game = Game(
                title=title,
                game_id=game_id,
                category=category,
                cover_url=cover_url,
                description=description,
                game_url=game_url
            )
            
            logger.debug(f"Parsed game: {title}")
            return game
        
        except Exception as e:
            logger.debug(f"Error parsing game element: {e}")
            return None
    
    def get_game_details(self, game_url: str) -> Optional[Game]:
        """
        Fetch detailed information for a specific game.
        
        Args:
            game_url: URL to game page
            
        Returns:
            Game object with detailed information
        """
        try:
            logger.info(f"Fetching game details: {game_url}")
            
            # Fetch page - use FlareSolverr if available, otherwise direct request
            if self.flaresolverr:
                html = self._fetch_with_flaresolverr(game_url)
            else:
                html = self._fetch_direct(game_url)
            
            if not html:
                raise ScraperException("No HTML response received")
            
            soup = BeautifulSoup(html, "html.parser")
            
            # Extract game information
            title = soup.find("h1")
            title = title.get_text(strip=True) if title else "Unknown"
            
            game_id = self._extract_game_id(game_url)
            
            # Extract organized download options
            download_options = self._extract_download_options(soup)
            
            # Also extract flat list for backwards compatibility
            links = self._extract_download_links(soup)
            
            # Extract metadata
            size = self._extract_game_size(soup)
            release_date = self._extract_release_date(soup)
            category = self._determine_category_from_page(soup)
            
            game = Game(
                title=title,
                game_id=game_id,
                category=category,
                game_url=game_url,
                size=size,
                release_date=release_date,
                download_options=download_options,
                links=links
            )
            
            logger.info(f"Retrieved details for: {title}")
            return game
        
        except Exception as e:
            logger.error(f"Failed to get game details: {e}")
            return None
    
    def _extract_game_id(self, url: str) -> str:
        """
        Extract game ID from URL.
        
        Args:
            url: Game URL
            
        Returns:
            Game ID
        """
        # Extract from URL slug
        match = re.search(r'/([a-z0-9-]+)/?$', url.lower())
        if match:
            return match.group(1)
        return url.split("/")[-1] or "unknown"
    
    def _extract_download_links(self, soup: BeautifulSoup) -> List[GameLink]:
        """
        Extract download links from game page.
        
        Args:
            soup: BeautifulSoup object of game page
            
        Returns:
            List of GameLink objects
        """
        links = []
        
        # Look for download links (adjust selectors based on actual HTML structure)
        link_elements = soup.find_all("a", href=re.compile(r"(http|magnet|decrypt)"))
        
        for elem in link_elements:
            try:
                url = elem.get("href", "")
                title = elem.get_text(strip=True)
                
                if url and title and not title.startswith("http"):
                    link = GameLink(
                        url=url,
                        title=title
                    )
                    links.append(link)
            except Exception as e:
                logger.debug(f"Error parsing link: {e}")
                continue
        
        logger.debug(f"Extracted {len(links)} download links")
        return links
    
    def _extract_download_options(self, soup: BeautifulSoup) -> List['DownloadOption']:
        """
        Extract organized download options from game page.
        Structure on nswgame.com:
        - "Download ver - NSP - US" (explicit header OR implicit)
          - "Game: link1..."
          - "Update X.X.X: link1..."
        - (no header) "Game + Update X.X.X: link1..." (XCI - inferred)
        - (no header) "Game: link1..." (NSZ or another variant - inferred)
        
        Strategy: Detect sections by content type and position.
        """
        from app.models import DownloadOption
        import re
        
        options = []
        
        try:
            # Strategy: Look for su-spoiler-title divs (section headers) and their content divs
            section_divs = soup.find_all("div", class_="su-spoiler-title")
            logger.debug(f"Found {len(section_divs)} su-spoiler-title divs")
            
            # Process each su-spoiler-title div
            for title_div in section_divs:
                section_text = title_div.get_text(strip=True)
                if not section_text:
                    continue
                
                logger.debug(f"Processing section: '{section_text[:80]}'")
                current_section = section_text
                
                # Find the next su-spoiler-content div after this title
                content_div = title_div.find_next("div", class_="su-spoiler-content")
                if not content_div:
                    logger.debug(f"No content div found after section: '{section_text[:80]}'")
                    continue
                
                # Get all paragraphs within this content div
                section_paras = content_div.find_all("p")
                logger.debug(f"Found {len(section_paras)} paragraphs in section: '{section_text[:80]}'")
                
                # Process paragraphs in this section
                for para in section_paras:
                    para_text = para.get_text(strip=True)
                    
                    # Check for "Note:" marker (for "Game Version" sections within su-spoiler)
                    if "Note" in para_text and ":" in para_text:
                        note_match = re.search(r"Note\s*:\s*(.+?)\s*[\(\:]", para_text)
                        if note_match:
                            section_name = note_match.group(1).strip()
                            if len(section_name) > 50:
                                section_name = section_name[:50]
                            current_section = f"Game Version - {section_name}"
                            logger.debug(f"Found Note-based subsection: '{current_section}'")
                            continue
                    
                    # Check for subsection markers: Game, Update, Game+Update
                    game_match = re.search(r"^Game\s*:", para_text)
                    update_match = re.search(r"^Update\s+([\d.]+)", para_text)
                    game_update_match = re.search(r"^Game\s*\+\s*Update\s+([\d.]+)", para_text)
                    generic_section_match = re.search(r"^(.+?)\s*:", para_text)  # Fallback: anything ending with :
                    
                    subsection_name = None
                    working_section = current_section
                    
                    if game_update_match:
                        # "Game + Update X.X.X" format
                        version = game_update_match.group(1)
                        subsection_name = f"Game + Update {version}"
                    elif update_match:
                        # "Update X.X.X" format
                        version = update_match.group(1)
                        subsection_name = f"Update {version}"
                    elif game_match:
                        # "Game:" format
                        subsection_name = "Game"
                    elif generic_section_match:
                        # Fallback: Match any text ending with colon
                        # e.g., "DLCs + 2 Expansions:", "Language Pack DLC (Polish, Russian):"
                        label = generic_section_match.group(1).strip()
                        # Only use it if it looks like a section header (not just random text)
                        # and has some content (avoid single words like "Note", already handled separately)
                        if label and len(label) > 3 and label.lower() not in ["note", "game", "update"]:
                            subsection_name = label
                    
                    # Extract links if we have subsection
                    if subsection_name and working_section:
                        links_in_para = para.find_all("a", href=True)
                        if links_in_para:
                            # Create option name
                            option_name = f"{working_section} - {subsection_name}"
                            
                            game_links = [GameLink(url=a.get("href"), title=a.get_text(strip=True) or a.get("title", "Link")) 
                                         for a in links_in_para]
                            
                            # Check if option already exists (deduplication)
                            existing_option = next((opt for opt in options if opt.name == option_name), None)
                            if existing_option:
                                existing_option.links.extend(game_links)
                                logger.debug(f"Merged into existing option '{option_name}': added {len(game_links)} links")
                            else:
                                new_option = DownloadOption(
                                    name=option_name,
                                    description=f"{subsection_name} for {working_section}",
                                    links=game_links,
                                    selected=True
                                )
                                options.append(new_option)
                                logger.debug(f"Created option: '{option_name}' ({len(game_links)} links)")
            
            logger.debug(f"Total options extracted: {len(options)}")
            
            if options:
                for opt in options:
                    logger.debug(f"Returning: {opt.name}")
                return options
            
            # Fallback
            logger.debug("No structured options found, using fallback")
            all_links = self._extract_download_links(soup)
            if all_links:
                if len(all_links) > 20:
                    chunk_size = 10
                    for i in range(0, len(all_links), chunk_size):
                        chunk = all_links[i:i+chunk_size]
                        option = DownloadOption(
                            name=f"Download Links ({i//chunk_size + 1})",
                            description=f"Links {i+1}-{min(i+chunk_size, len(all_links))}",
                            links=chunk
                        )
                        options.append(option)
                else:
                    option = DownloadOption(
                        name="Available Links",
                        description="All available download mirrors",
                        links=all_links
                    )
                    options.append(option)
            
            return options
        
        except Exception as e:
            logger.error(f"Error extracting download options: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return []
    
    def _extract_game_size(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract game size from page."""
        size_text = soup.find(string=re.compile(r"(\d+\.?\d*\s*(GB|MB))"))
        return size_text if size_text else None
    
    def _extract_release_date(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract release date from page."""
        date_patterns = [
            r"\d{4}-\d{2}-\d{2}",
            r"\d{1,2}/\d{1,2}/\d{4}"
        ]
        
        for pattern in date_patterns:
            date_text = soup.find(string=re.compile(pattern))
            if date_text:
                return date_text
        
        return None
    
    def _determine_category(self, element) -> GameCategory:
        """Determine game category from element."""
        text = element.get_text().lower()
        
        if "switch" in text or "nswitch" in text:
            return GameCategory.SWITCH
        elif "wii u" in text:
            return GameCategory.WII_U
        elif "wii" in text:
            return GameCategory.WII
        elif "3ds" in text:
            return GameCategory.THREE_DS
        elif "ds" in text:
            return GameCategory.DS
        
        return GameCategory.UNKNOWN
    
    def _determine_category_from_page(self, soup: BeautifulSoup) -> GameCategory:
        """Determine game category from full page."""
        text = soup.get_text().lower()
        url = soup.find("link", rel="canonical")
        url_text = url.get("href", "").lower() if url else ""
        
        combined = text + " " + url_text
        
        if "switch" in combined or "nswitch" in combined:
            return GameCategory.SWITCH
        elif "wii u" in combined:
            return GameCategory.WII_U
        elif "wii" in combined:
            return GameCategory.WII
        elif "3ds" in combined:
            return GameCategory.THREE_DS
        elif "ds" in combined:
            return GameCategory.DS
        
        return GameCategory.UNKNOWN
