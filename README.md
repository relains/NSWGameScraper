# NSWGame Downloader

A cross-platform desktop application for downloading games from nswgame.com via JDownloader2, with automatic Cloudflare bypass using FlareSolverr.

## Features

- 🎮 Search and download games from nswgame.com
- 📥 Direct integration with JDownloader2 (local API and My.JDownloader cloud API)
- 🛡️ Optional Cloudflare/Captcha bypass using FlareSolverr
- 🖥️ Cross-platform GUI (Windows and Linux)
- 📦 Standalone executables available - no Python installation needed
- 🔐 Secure credential management
- 🔄 Intelligent mirror selection - automatically creates separate packages for each download source
- 🧹 **Automatic link cleanup** - removes offline/inactive links after adding to JDownloader2
- 🔗 **Duplicate file detection** - identifies and normalizes files with identical sizes for multi-source downloading
- ⚙️ Configurable settings for all services

## Requirements

- **Python 3.10+** (for running from source)
- **Windows 10+** or **Ubuntu 20.04+**
- **JDownloader2** installed and running (local or cloud via My.JDownloader)
- **My.JDownloader account** (optional, for cloud API when local API unavailable)
- **Docker** (optional, for running FlareSolverr to bypass Cloudflare)

**Note:** Pre-built executables don't require Python - just download and run!

## Installation

### Windows

1. Clone the repository
2. Install Python 3.10 or higher
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the application:
   ```bash
   python -m app.main
   ```

### Ubuntu/Linux

```bash
# Install dependencies
sudo apt-get install python3-pip python3-dev

# Clone and setup
git clone <repository-url>
cd NSWGameScraper
pip install -r requirements.txt

# Run application
python3 -m app.main
```

## Configuration

The application will automatically create a `.env` file with default settings on first run.

To customize settings, either:
1. Edit the `.env` file directly, or
2. Use the Settings dialog in the application

### Configuration Options

Copy `.env.example` to `.env` and customize:

```env
# JDownloader2 Configuration (Required)
JDOWNLOADER_LOCAL_URL=http://localhost:3129

# My.JDownloader Cloud API (Optional - for remote connections)
#MYJD_EMAIL=your_email@example.com
#MYJD_PASSWORD=your_password
#MYJD_DEVICE_NAME=your_device_name

# FlareSolverr Configuration (Optional but Recommended)
# Helps bypass Cloudflare protection - leave commented if not using
#FLARESOLVERR_URL=http://localhost:8191

# Application Settings
APP_DEBUG=False
APP_LOG_LEVEL=INFO
APP_THEME=dark
```

**Notes:** 
- **JDownloader2**: Required. You need either local API access OR My.JDownloader cloud credentials
- **FlareSolverr**: Optional but recommended. The app will work without it but may fail if Cloudflare protection is active on nswgame.com

## Docker Setup (FlareSolverr - Optional)

```bash
docker-compose -f docker/docker-compose.yml up -d
```

This will start FlareSolverr on port 8191 and make it accessible to the application.

## Usage

1. **Configure Services**: Set up FlareSolverr and JDownloader2 credentials in Settings
2. **Search Games**: Enter a game name in the search box and click Search
3. **View Details**: Click "Download" button to see available download options and mirrors
4. **Select Options**: Choose which game components to download (Base Game, Updates, DLC)
5. **Download**: Click "Download Selected" - links will be added to JDownloader2 with intelligent mirror management
6. **Automatic Processing**: After adding links, the application will:
   - Remove any offline/inactive links automatically
   - Detect files with identical sizes within each package
   - Normalize duplicate file names so JDownloader2 can use multi-source downloading
7. **Manage in JD2**: JDownloader2 will automatically select the best available mirror for each download

## Post-Download Processing

After adding links to JDownloader2, the application automatically performs:

### Offline Link Removal
- Queries all added links to check their availability status
- Removes any links marked as `OFFLINE` or `TEMP_OFFLINE`
- Keeps your download queue clean and ready

### Duplicate File Normalization
- Within each package, groups files by their exact size
- When multiple files have identical sizes (likely the same file from different mirrors):
  - Uses the first filename as the canonical name
  - Renames all other files to match
  - This enables JDownloader2's multi-source downloading feature
  - Results in faster downloads by using multiple mirrors simultaneously

**Example:**
```
Before normalization:
- game.nsp (5.2 GB)
- game_mirror1.nsp (5.2 GB)
- game_copy.nsp (5.2 GB)

After normalization:
- game.nsp (5.2 GB)
- game.nsp (5.2 GB)  [renamed from game_mirror1.nsp]
- game.nsp (5.2 GB)  [renamed from game_copy.nsp]

JDownloader2 now recognizes these as the same file and downloads from all sources!
```

## Architecture

- **GUI Layer**: PyQt6 desktop interface with responsive threading
- **Service Clients**: Modular clients for FlareSolverr, JDownloader2, and NSWGame scraper
- **Workers**: Background threads for scraping and downloading
- **Models**: Data structures for games, tasks, and configuration
- **Utils**: Logging, configuration management, and helpers

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Code Style

```bash
black app/
flake8 app/
```

## Troubleshooting

### FlareSolverr Connection Issues
- Ensure Docker is running: `docker ps`
- Check if FlareSolverr is accessible: `curl http://localhost:8191/v1`

### JDownloader2 Connection Issues
- Ensure JDownloader2 is installed and running
- For cloud API: MyJDownloader account credentials must be correct
- For local API: Check if port 3128 is accessible
- Check logs in `logs/nswgame.log` for detailed error information

## License

MIT License - See LICENSE file for details

## Support

For issues, feature requests, or contributions, please open an issue on GitHub.
