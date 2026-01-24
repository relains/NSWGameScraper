"""Main PyQt6 GUI application."""

import sys
import uuid
import re
from pathlib import Path
from datetime import datetime
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QMessageBox, QDialog, QComboBox, QSpinBox, QCheckBox, QTextEdit, QProgressBar,
    QScrollArea, QGroupBox, QProgressDialog
)
from PyQt6.QtCore import Qt, pyqtSlot, QSize
from PyQt6.QtGui import QIcon, QColor

from app.models import DownloadTask, DownloadStatus, GameCategory
from app.services import (
    FlareSolverrClient, JDownloaderClient, NSWGameScraper
)
from app.workers import ScraperWorker, DownloadWorker, HealthCheckWorker, GameDetailsWorker
from app.utils import logger, load_config, save_config, setup_logger


class SettingsDialog(QDialog):
    """Settings configuration dialog."""
    
    def __init__(self, config, parent=None):
        """Initialize settings dialog."""
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("Settings")
        self.setGeometry(100, 100, 600, 550)
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI components."""
        from PyQt6.QtWidgets import QFormLayout, QGroupBox
        
        layout = QVBoxLayout()
        layout.setSpacing(10)
        
        # Create scroll area for settings
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setSpacing(15)
        scroll_layout.setContentsMargins(10, 10, 10, 10)

        # FlareSolverr Settings
        flare_group = QGroupBox("FlareSolverr Configuration (Optional)")
        flare_layout = QFormLayout()
        flare_layout.setSpacing(8)
        
        self.flaresolverr_url_input = QLineEdit(self.config.flaresolverr_url or "")
        self.flaresolverr_url_input.setPlaceholderText("http://localhost:8191 (optional)")
        flare_layout.addRow("URL:", self.flaresolverr_url_input)
        
        flare_group.setLayout(flare_layout)
        scroll_layout.addWidget(flare_group)
        
        # JDownloader Settings
        jd_group = QGroupBox("JDownloader2 Configuration")
        jd_layout = QFormLayout()
        jd_layout.setSpacing(8)
        
        self.jd_url_input = QLineEdit(self.config.jdownloader_local_url)
        self.jd_url_input.setPlaceholderText("http://localhost:3128")
        jd_layout.addRow("Local API URL:", self.jd_url_input)
        
        jd_group.setLayout(jd_layout)
        scroll_layout.addWidget(jd_group)
        
        # My.JDownloader Cloud API
        myjd_group = QGroupBox("My.JDownloader Cloud API (Optional)")
        myjd_layout = QFormLayout()
        myjd_layout.setSpacing(8)
        
        self.myjd_email_input = QLineEdit(self.config.myjd_email or "")
        self.myjd_email_input.setPlaceholderText("your_email@example.com")
        myjd_layout.addRow("Email:", self.myjd_email_input)
        
        self.myjd_password_input = QLineEdit(self.config.myjd_password or "")
        self.myjd_password_input.setPlaceholderText("Your password")
        self.myjd_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        myjd_layout.addRow("Password:", self.myjd_password_input)
        
        self.myjd_device_input = QLineEdit(self.config.myjd_device_name or "")
        self.myjd_device_input.setPlaceholderText("NSWGameScraper")
        myjd_layout.addRow("Device Name:", self.myjd_device_input)
        
        myjd_group.setLayout(myjd_layout)
        scroll_layout.addWidget(myjd_group)
        
        # Application Settings
        app_group = QGroupBox("Application Settings")
        app_layout = QFormLayout()
        app_layout.setSpacing(8)
        
        self.log_level_combo = QComboBox()
        self.log_level_combo.addItems(["DEBUG", "INFO", "WARNING", "ERROR"])
        self.log_level_combo.setCurrentText(self.config.app_log_level)
        app_layout.addRow("Log Level:", self.log_level_combo)
        
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["dark", "light"])
        self.theme_combo.setCurrentText(self.config.app_theme)
        app_layout.addRow("Theme:", self.theme_combo)
        
        app_group.setLayout(app_layout)
        scroll_layout.addWidget(app_group)
        
        # Download Settings
        download_group = QGroupBox("Download Settings")
        download_layout = QFormLayout()
        download_layout.setSpacing(8)
        
        self.timeout_spin = QSpinBox()
        self.timeout_spin.setRange(30, 3600)
        self.timeout_spin.setSuffix(" sec")
        self.timeout_spin.setValue(self.config.download_timeout)
        download_layout.addRow("Timeout:", self.timeout_spin)
        
        self.retry_spin = QSpinBox()
        self.retry_spin.setRange(1, 10)
        self.retry_spin.setValue(self.config.retry_attempts)
        download_layout.addRow("Retry Attempts:", self.retry_spin)
        
        self.retry_delay_spin = QSpinBox()
        self.retry_delay_spin.setRange(1, 60)
        self.retry_delay_spin.setSuffix(" sec")
        self.retry_delay_spin.setValue(self.config.retry_delay)
        download_layout.addRow("Retry Delay:", self.retry_delay_spin)
        
        download_group.setLayout(download_layout)
        scroll_layout.addWidget(download_group)
        
        # Normalization Settings
        norm_group = QGroupBox("File Normalization")
        norm_layout = QFormLayout()
        norm_layout.setSpacing(8)
        
        tolerance_container = QHBoxLayout()
        self.tolerance_spin = QSpinBox()
        self.tolerance_spin.setRange(0, 10)
        self.tolerance_spin.setValue(int(self.config.normalize_size_tolerance))
        self.tolerance_spin.setSuffix("%")
        tolerance_container.addWidget(self.tolerance_spin)
        tolerance_container.addWidget(QLabel("(e.g., 3% allows 3.7 GB ≈ 3.701 GB)"))
        tolerance_container.addStretch()
        
        norm_layout.addRow("Size Tolerance:", tolerance_container)
        
        norm_group.setLayout(norm_layout)
        scroll_layout.addWidget(norm_group)
        
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)
        
        # Buttons
        button_layout = QHBoxLayout()
        save_btn = QPushButton("Save")
        cancel_btn = QPushButton("Cancel")
        test_btn = QPushButton("Test Connections")
        
        save_btn.clicked.connect(self.accept)
        cancel_btn.clicked.connect(self.reject)
        test_btn.clicked.connect(self.test_connections)
        
        button_layout.addWidget(test_btn)
        button_layout.addStretch()
        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def test_connections(self):
        """Test service connections."""
        try:
            results = []
            
            # Test FlareSolverr
            try:
                flaresolverr_url = self.flaresolverr_url_input.text()
                if flaresolverr_url:
                    flaresolverr = FlareSolverrClient(flaresolverr_url)
                    if flaresolverr.health_check():
                        results.append("✓ FlareSolverr: Connected")
                    else:
                        results.append("✗ FlareSolverr: Failed")
                else:
                    results.append("⚠ FlareSolverr: Not configured (optional)")
            except Exception as e:
                results.append(f"✗ FlareSolverr: {str(e)}")
            
            message = "\n".join(results)
            QMessageBox.information(self, "Connection Test", message)
        
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Test failed: {str(e)}")
    
    def get_config(self):
        """Get updated configuration."""
        self.config.flaresolverr_url = self.flaresolverr_url_input.text() or None
        self.config.jdownloader_local_url = self.jd_url_input.text()
        self.config.myjd_email = self.myjd_email_input.text() or None
        self.config.myjd_password = self.myjd_password_input.text() or None
        self.config.myjd_device_name = self.myjd_device_input.text() or None
        self.config.app_log_level = self.log_level_combo.currentText()
        self.config.app_theme = self.theme_combo.currentText()
        self.config.download_timeout = self.timeout_spin.value()
        self.config.retry_attempts = self.retry_spin.value()
        self.config.retry_delay = self.retry_delay_spin.value()
        self.config.normalize_size_tolerance = float(self.tolerance_spin.value())
        return self.config


class DownloadOptionsDialog(QDialog):
    """Dialog for selecting which download options to use."""
    
    def __init__(self, game, parent=None):
        """Initialize download options dialog."""
        super().__init__(parent)
        self.game = game
        self.setWindowTitle(f"Select Download Options - {game.title}")
        self.setGeometry(100, 100, 800, 600)
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI components."""
        layout = QVBoxLayout()
        
        # Title
        title = QLabel(f"<b>{self.game.title}</b>")
        title.setStyleSheet("font-size: 14px; font-weight: bold;")
        layout.addWidget(title)
        
        layout.addWidget(QLabel("Select which downloads to queue:"))
        layout.addSpacing(10)
        
        # Checkboxes for each download option with scrollable area
        self.option_checkboxes = []
        
        if self.game.download_options:
            # Scrollable area for options
            scroll_area = QScrollArea()
            scroll_area.setWidgetResizable(True)
            scroll_widget = QWidget()
            scroll_layout = QVBoxLayout(scroll_widget)
            
            # Group options by their main section type
            # For format: "Download ver - NSP - 0100E67012924000 (Region Free) - Game"
            # Section should be: "Download ver - NSP - 0100E67012924000 (Region Free)"
            # Subsection should be: "Game"
            sections = {}
            for option in self.game.download_options:
                section_key = option.name
                subsection_name = option.name
                
                # Find the last " - " separator to split section from subsection
                last_dash_idx = option.name.rfind(" - ")
                if last_dash_idx != -1:
                    section_key = option.name[:last_dash_idx]
                    subsection_name = option.name[last_dash_idx + 3:]
                
                if section_key not in sections:
                    sections[section_key] = []
                sections[section_key].append((subsection_name, option))
            
            # Create group boxes for each section
            for section_key in sorted(sections.keys()):
                options_in_section = sections[section_key]
                
                section_box = QGroupBox(section_key)
                section_layout = QVBoxLayout()
                
                # Add checkboxes for each subsection within this section
                for subsection_name, option in options_in_section:
                    # Create checkbox for this subsection
                    checkbox = QCheckBox(subsection_name)
                    checkbox.stateChanged.connect(lambda state, opt=option: self.on_option_checked(opt))
                    section_layout.addWidget(checkbox)
                    
                    # Store info
                    self.option_checkboxes.append({
                        'checkbox': checkbox,
                        'option': option
                    })
                
                section_box.setLayout(section_layout)
                scroll_layout.addWidget(section_box)
                scroll_layout.addSpacing(5)
            
            scroll_layout.addStretch()
            scroll_area.setWidget(scroll_widget)
            layout.addWidget(scroll_area)
        else:
            layout.addWidget(QLabel("No download options available"))
        
        layout.addSpacing(10)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        select_all_btn = QPushButton("Select All")
        select_all_btn.clicked.connect(self.select_all)
        button_layout.addWidget(select_all_btn)
        
        deselect_all_btn = QPushButton("Deselect All")
        deselect_all_btn.clicked.connect(self.deselect_all)
        button_layout.addWidget(deselect_all_btn)
        
        button_layout.addStretch()
        
        ok_btn = QPushButton("Download Selected")
        ok_btn.clicked.connect(self.accept)
        button_layout.addWidget(ok_btn)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
        self.setLayout(layout)
    
    def on_option_checked(self, option):
        """Handle option checkbox change."""
        # Update the option's selected state
        for item in self.option_checkboxes:
            if item['option'] == option:
                item['option'].selected = item['checkbox'].isChecked()
                break
    
    def select_all(self):
        """Select all options."""
        for item in self.option_checkboxes:
            item['checkbox'].setChecked(True)
    
    def deselect_all(self):
        """Deselect all options."""
        for item in self.option_checkboxes:
            item['checkbox'].setChecked(False)
    
    def get_selected_links(self):
        """Get all links from selected options."""
        selected_links = []
        for item in self.option_checkboxes:
            if item['checkbox'].isChecked():
                selected_links.extend([link.url for link in item['option'].links])
        return selected_links
    
    def get_selected_options(self):
        """Get selected download options (for grouped package creation)."""
        selected_options = []
        for item in self.option_checkboxes:
            if item['checkbox'].isChecked():
                option = item['option']
                # Add all links - worker will create one package per link (mirror)
                selected_options.append(option)
        return selected_options


class SearchTab(QWidget):
    """Search and browse games tab."""
    
    def __init__(self, scraper: NSWGameScraper, config):
        """Initialize search tab."""
        super().__init__()
        self.scraper = scraper
        self.config = config
        self.current_results = []
        self.scraper_worker = None
        self.details_worker = None
        self.pending_game_for_queue = None
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI components."""
        layout = QVBoxLayout()
        
        # Search bar
        search_layout = QHBoxLayout()
        search_layout.addWidget(QLabel("Game Title:"))
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Enter game name...")
        self.search_input.returnPressed.connect(self.perform_search)
        search_layout.addWidget(self.search_input)
        
        self.search_btn = QPushButton("Search")
        self.search_btn.clicked.connect(self.perform_search)
        search_layout.addWidget(self.search_btn)
        
        layout.addLayout(search_layout)
        
        # Results table
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(2)
        self.results_table.setHorizontalHeaderLabels(["Title", "Action"])
        self.results_table.horizontalHeader().setStretchLastSection(False)
        # Set column widths - Title wide, Action narrow
        self.results_table.setColumnWidth(0, 600)  # Title
        self.results_table.setColumnWidth(1, 120)  # Action
        layout.addWidget(self.results_table)
        
        # Status bar
        self.status_label = QLabel("Ready")
        layout.addWidget(self.status_label)
        
        self.setLayout(layout)
    
    def perform_search(self):
        """Perform game search."""
        query = self.search_input.text().strip()
        if not query:
            QMessageBox.warning(self, "Input Error", "Please enter a game name")
            return
        
        self.search_btn.setEnabled(False)
        self.status_label.setText(f"Searching for: {query}...")
        
        # Stop previous worker if running
        if self.scraper_worker and self.scraper_worker.isRunning():
            self.scraper_worker.quit()
            self.scraper_worker.wait()
        
        # Create and start new worker thread
        self.scraper_worker = ScraperWorker(self.scraper, query)
        self.scraper_worker.search_completed.connect(self.display_results)
        self.scraper_worker.search_failed.connect(self.search_error)
        self.scraper_worker.start()
    
    @pyqtSlot(object)
    def display_results(self, result):
        """Display search results."""
        self.search_btn.setEnabled(True)
        self.current_results = result.games
        
        # Clear table
        self.results_table.setRowCount(0)
        
        # Add results to table
        for i, game in enumerate(result.games):
            self.results_table.insertRow(i)
            
            self.results_table.setItem(i, 0, QTableWidgetItem(game.title))
            
            # Add button
            btn = QPushButton("Download")
            btn.clicked.connect(lambda checked, row=i: self.add_to_queue(row))
            self.results_table.setCellWidget(i, 1, btn)
        
        self.status_label.setText(f"Found {len(result.games)} games")
    
    @pyqtSlot(str)
    def search_error(self, error):
        """Handle search error."""
        self.search_btn.setEnabled(True)
        self.status_label.setText("Search failed")
        QMessageBox.critical(self, "Search Error", error)
    
    def add_to_queue(self, row):
        """Add game to download queue."""
        if 0 <= row < len(self.current_results):
            game = self.current_results[row]
            logger.debug(f"Adding to queue: {game.title}")
            
            # Extract download links from the game if they're already loaded
            links = [link.url for link in game.links] if game.links else []
            
            # If no links yet and we have a game URL, fetch them
            if not links and game.game_url:
                # Show a loading message
                self.status_label.setText(f"Fetching details for {game.title}...")
                self.pending_game_for_queue = (game, row)
                
                # Stop previous worker if running
                if self.details_worker and self.details_worker.isRunning():
                    self.details_worker.quit()
                    self.details_worker.wait()
                
                # Create and start details worker
                self.details_worker = GameDetailsWorker(self.scraper, game.game_url)
                self.details_worker.details_loaded.connect(self.on_game_details_loaded)
                self.details_worker.details_failed.connect(self.on_game_details_failed)
                self.details_worker.start()
            else:
                # We have links, proceed with queueing
                self.queue_download_task(game, links)
    
    @pyqtSlot(object)
    def on_game_details_loaded(self, game):
        """Handle loaded game details."""
        if self.pending_game_for_queue:
            original_game, row = self.pending_game_for_queue
            # Update the game in our results with the links
            self.current_results[row] = game
            links = [link.url for link in game.links]
            self.queue_download_task(game, links)
            self.pending_game_for_queue = None
    
    @pyqtSlot(str)
    def on_game_details_failed(self, error):
        """Handle game details loading failure."""
        logger.error(f"Failed to load game details: {error}")
        QMessageBox.critical(
            self,
            "Error",
            f"Failed to fetch game details: {error}"
        )
        self.status_label.setText("Ready")
        self.pending_game_for_queue = None
    
    def queue_download_task(self, game, links):
        """Queue a download task for a game."""
        # Show download options dialog if we have organized options
        selected_options = None
        if game.download_options:
            dialog = DownloadOptionsDialog(game, self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                selected_options = dialog.get_selected_options()
                if not selected_options:
                    QMessageBox.warning(
                        self,
                        "No Selection",
                        "Please select at least one download option"
                    )
                    return
                # Flatten links for backwards compatibility
                links = []
                for opt in selected_options:
                    links.extend([link.url for link in opt.links])
            else:
                # User cancelled
                self.status_label.setText("Ready")
                return
        else:
            # Fallback to all links if no organized options
            if not links:
                QMessageBox.warning(
                    self,
                    "No Links",
                    f"No download links found for {game.title}"
                )
                self.status_label.setText("Ready")
                return
        
        # Find the parent window
        parent = self.parent()
        while parent and not isinstance(parent, MainWindow):
            parent = parent.parent()
        
        if parent and isinstance(parent, MainWindow):
            # Create a task with the game and links
            task_id = str(uuid.uuid4())[:8]
            
            task = DownloadTask(
                task_id=task_id,
                game=game,
                links=links,
                status=DownloadStatus.PENDING,
                selected_options=selected_options  # Pass selected options for grouped packages
            )
            
            # Add to download queue in main window
            parent.add_download_task(task)
            
            # Create auto-closing message box
            from PyQt6.QtCore import QTimer
            msg = QMessageBox(self)
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setWindowTitle("Added")
            msg.setText(f"Added {game.title} to queue\n\n(Auto-closing in 5 seconds)")
            msg.setStandardButtons(QMessageBox.StandardButton.Ok)
            
            # Auto-close after 5 seconds
            QTimer.singleShot(5000, msg.close)
            
            msg.exec()
            self.status_label.setText("Ready")
        else:
            QMessageBox.warning(self, "Error", "Could not add to queue")
            self.status_label.setText("Ready")


class MainWindow(QMainWindow):
    """Main application window."""
    
    def __init__(self):
        """Initialize main window."""
        super().__init__()
        
        # Load configuration
        self.config = load_config()
        
        # Initialize services
        # FlareSolverr is optional - only initialize if URL is provided
        self.flaresolverr = None
        if self.config.flaresolverr_url:
            self.flaresolverr = FlareSolverrClient(self.config.flaresolverr_url)
        else:
            logger.warning("FlareSolverr not configured - some features may not work if Cloudflare protection is enabled")
        
        self.jdownloader = JDownloaderClient(
            email=self.config.myjd_email or "",
            password=self.config.myjd_password or "",
            local_url=self.config.jdownloader_local_url,
            device_name=self.config.myjd_device_name or None,
            normalize_size_tolerance=self.config.normalize_size_tolerance
        )
        self.scraper = NSWGameScraper(self.flaresolverr)
        
        # Store worker threads
        self.health_check_worker = None
        self.scraper_workers = []
        self.download_workers = []
        self.progress_dialog = None  # For download progress display
        
        # Setup UI
        self.setWindowTitle("NSWGame Downloader")
        self.setGeometry(100, 100, 1000, 700)
        
        # Set window icon
        try:
            icon_path = "app/resources/app_icon.png"
            if Path(icon_path).exists():
                self.setWindowIcon(QIcon(icon_path))
                logger.debug(f"Window icon loaded from {icon_path}")
        except Exception as e:
            logger.warning(f"Could not load window icon: {e}")
        
        self.init_ui()
        
        # Health check
        self.check_services_health()
        
        logger.debug("Main window initialized")
    
    def init_ui(self):
        """Initialize UI components."""
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        # Tab widget
        self.tabs = QTabWidget()
        
        # Search tab
        self.search_tab = SearchTab(self.scraper, self.config)
        self.tabs.addTab(self.search_tab, "Search Games")
        
        # Settings tab
        self.settings_action = self.create_settings_menu()
        
        layout.addWidget(self.tabs)
        
        # Menu bar
        menubar = self.menuBar()
        
        file_menu = menubar.addMenu("File")
        settings_action = file_menu.addAction("Settings")
        settings_action.triggered.connect(self.open_settings)
        
        file_menu.addSeparator()
        exit_action = file_menu.addAction("Exit")
        exit_action.triggered.connect(self.close)
        
        # Help menu
        help_menu = menubar.addMenu("Help")
        about_action = help_menu.addAction("About")
        about_action.triggered.connect(self.show_about)
        
        # Status bar
        self.statusBar().showMessage("Ready")
    
    def create_settings_menu(self):
        """Create settings menu action."""
        return None
    
    def open_settings(self):
        """Open settings dialog."""
        dialog = SettingsDialog(self.config, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.config = dialog.get_config()
            save_config(self.config)
            logger.info("Settings saved to .env file")
            QMessageBox.information(self, "Settings", "Settings updated and saved successfully")
    
    def show_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self,
            "About NSWGame Downloader",
            "NSWGame Downloader v0.1.0\n\n"
            "A cross-platform application for downloading games\n"
            "from nswgame.com via JDownloader2.\n\n"
            "https://github.com/relains/NSWGameScraper"
        )
    
    def add_download_task(self, task: DownloadTask):
        """Add download task and start the download worker."""
        # Start download worker if links exist
        if task.links:
            logger.info(f"Starting download for: {task.game.title} with {len(task.links)} links")
            # Pass FlareSolverr client for Cloudflare bypass
            download_worker = DownloadWorker(task, self.jdownloader, self.flaresolverr)
            
            # Create and show progress dialog
            self.progress_dialog = QProgressDialog(
                f"Adding {task.game.title} to JDownloader2...",
                "Cancel",
                0, 100,
                self
            )
            self.progress_dialog.setWindowTitle("Downloading...")
            self.progress_dialog.setWindowModality(Qt.WindowModality.WindowModal)
            self.progress_dialog.setAutoClose(True)
            self.progress_dialog.show()
            
            # Connect signals
            download_worker.progress_update.connect(
                lambda msg: self.progress_dialog.setLabelText(msg) if self.progress_dialog else None
            )
            download_worker.download_completed.connect(
                lambda t: self.on_download_completed(t)
            )
            download_worker.download_failed.connect(
                lambda t, err: self.on_download_failed(t, err)
            )
            
            # Track the worker for cleanup
            self.download_workers.append(download_worker)
            download_worker.start()
        else:
            logger.warning(f"No download links available for: {task.game.title}")
            QMessageBox.warning(
                self,
                "No Links",
                f"No download links found for {task.game.title}. Please check the game page."
            )
    
    @pyqtSlot(DownloadTask)
    def on_download_completed(self, task: DownloadTask):
        """Handle download completion."""
        logger.info(f"Download completed: {task.game.title}")
        
        # Close progress dialog if open
        if self.progress_dialog:
            self.progress_dialog.close()
            self.progress_dialog = None
        
        # Show completion message based on method used
        if task.selected_options:
            # API method was used
            total_mirrors = sum(len(opt.links) for opt in task.selected_options)
            QMessageBox.information(
                self,
                "Download Added",
                f"✓ Successfully added {total_mirrors} download mirrors to JDownloader2!\n\n"
                f"Game: {task.game.title}\n"
                f"Packages: {len(task.selected_options)}\n\n"
                f"JDownloader2 will automatically select the best available mirror.\n"
                f"You can also manually select which mirror to download from in JDownloader2."
            )
        else:
            # Fallback to crawljob file check
            from pathlib import Path
            import tempfile
            
            safe_name = task.game.title.replace(' ', '_').replace('/', '_')
            crawljob_locations = [
                Path.home() / "AppData/Roaming/JDownloader2.0/folderwatch" / f"{safe_name}.crawljob",
                Path.home() / "AppData/Local/JDownloader2.0/folderwatch" / f"{safe_name}.crawljob",
                Path(tempfile.gettempdir()) / "nswgame_jd2_links" / f"{safe_name}.crawljob",
            ]
            
            crawljob_file = None
            for location in crawljob_locations:
                if location.exists():
                    crawljob_file = location
                    break
            
            if crawljob_file and "JDownloader" in str(crawljob_file):
                QMessageBox.information(
                    self,
                    "Download Ready",
                    f"Download package for {task.game.title} has been created!\n\n"
                    f"File: {crawljob_file.name}\n"
                    f"Location: {crawljob_file.parent}\n\n"
                    f"JDownloader2 should automatically import this package."
                )
            else:
                QMessageBox.information(
                    self,
                    "Download Ready",
                    f"Download for {task.game.title} has been added to JDownloader2!\n\n"
                    f"Check JDownloader2 to see the download queue."
                )
    
    @pyqtSlot(DownloadTask, str)
    def on_download_failed(self, task: DownloadTask, error: str):
        """Handle download failure."""
        logger.error(f"Download failed for {task.game.title}: {error}")
        
        # Close progress dialog if open
        if self.progress_dialog:
            self.progress_dialog.close()
            self.progress_dialog = None
        
        QMessageBox.critical(
            self,
            "Download Failed",
            f"Failed to download {task.game.title}:\n{error}"
        )
    
    def check_services_health(self):
        """Check health of all services."""
        # Stop previous worker if running
        if self.health_check_worker and self.health_check_worker.isRunning():
            self.health_check_worker.quit()
            self.health_check_worker.wait()
        
        clients = {}
        
        # Only check FlareSolverr if it's configured
        if self.flaresolverr:
            clients["FlareSolverr"] = self.flaresolverr
        
        self.health_check_worker = HealthCheckWorker(clients)
        self.health_check_worker.health_check_completed.connect(self.update_service_status)
        self.health_check_worker.start()
    
    @pyqtSlot(dict)
    def update_service_status(self, results):
        """Update service status."""
        status_parts = []
        for name, healthy in results.items():
            # Use ASCII-safe indicators
            status = "OK" if healthy else "FAIL"
            status_parts.append(f"{status}:{name}")
        
        status_text = " | ".join(status_parts)
        self.statusBar().showMessage(status_text)
        logger.debug(f"Service status: {status_text}")
    
    def closeEvent(self, event):
        """Handle window close event - clean up threads."""
        # Stop health check worker
        if self.health_check_worker and self.health_check_worker.isRunning():
            self.health_check_worker.quit()
            self.health_check_worker.wait()
        
        # Stop all scraper workers
        for worker in self.scraper_workers:
            if worker.isRunning():
                worker.quit()
                worker.wait()
        
        # Stop all download workers
        for worker in self.download_workers:
            if worker.isRunning():
                worker.quit()
                worker.wait()
        
        # Stop details worker in search tab
        if self.search_tab.details_worker and self.search_tab.details_worker.isRunning():
            self.search_tab.details_worker.quit()
            self.search_tab.details_worker.wait()
        
        # Cleanup FlareSolverr sessions
        try:
            self.flaresolverr.cleanup_sessions()
        except Exception as e:
            logger.error(f"Error cleaning up FlareSolverr sessions: {e}")
        
        logger.info("Application closing")
        event.accept()


def main():
    """Run the application."""
    app = QApplication(sys.argv)
    
    # Setup logging
    setup_logger(__name__)
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
