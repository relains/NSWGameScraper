# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.1] - 2026-01-24

### Added
- **Configurable file normalization tolerance**: Added `NORMALIZE_SIZE_TOLERANCE` setting (default 3%) in `.env` and Settings dialog
  - Allows matching files with slightly different reported sizes from different sources
  - Example: 3.7 GB and 3.701 GB are now recognized as the same file
  - User-configurable in 0-10% range
- **Web assets cleanup**: Automatically removes .js, .css, .png and other non-game files from LinkGrabber before normalization
  - Cleaner downloads without unnecessary web resources
  - Separate cleanup step in post-processing workflow
- **Intelligent canonical name selection**: Smart algorithm for choosing best filename when normalizing duplicates
  - Prioritizes names matching package keywords from scraper (most reliable)
  - Selects longest and most descriptive names
  - Avoids random character strings when possible
  - With detailed debug logging to track selection process
- **Comprehensive settings dialog**: All configuration options now available in GUI
  - JDownloader2 local and cloud API settings
  - My.JDownloader credentials and device name
  - Application logging level and theme
  - Download timeout, retry attempts, and retry delay
  - File normalization tolerance
  - Auto-closing notifications (5 second timeout)
- **Enhanced logging**: Debug logs now show detailed scoring and decision-making for file normalization

### Changed
- Settings dialog completely redesigned with QGroupBox and QFormLayout for better UX
- Increased normalization size tolerance from 1% to 3% by default for better match rate
- Settings dialog window size optimized (600x550) with compact spacing
- File normalization workflow: cleanup → normalize (in this order)
- More informative debug logging throughout normalization process
- Auto-closing message boxes for download added notifications

### Fixed
- Web assets (js, css, png files) no longer appear in normalized download packages
- Random character filenames no longer selected as canonical names
- Settings dialog no longer has excessive empty space
- Size tolerance calculation now accounts for multi-source reporting differences

### Technical Details
- Added `_is_game_file()` method to identify game files vs assets
- Added `_select_canonical_name()` with intelligent scoring algorithm
- Added `cleanup_web_assets()` pre-processing step
- Canonical name selection scoring: keywords (50pts) + length (2pts) + occurrence frequency (20pts)
- Enhanced `_rename_links()` with response logging for troubleshooting
- All post-processing operations include debug-level logging with full details

## [Unreleased]

## [Previous versions]
(Version history to be added)
