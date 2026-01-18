# Installation Guide

## Prerequisites

- **Python 3.10 or higher**: [Download Python](https://www.python.org/downloads/)
- **Docker** (for FlareSolverr): [Download Docker Desktop](https://www.docker.com/products/docker-desktop)
- **Git**: [Download Git](https://git-scm.com/)

## Windows Installation

### Step 1: Clone Repository

```bash
git clone https://github.com/relains/NSWGameScraper
cd NSWGameScraper
```

### Step 2: Configure Services

1. Copy `.env.example` to `.env` (or create new `.env`)
2. Edit `.env` with your configuration:
   ```
   FLARESOLVERR_URL=http://localhost:8191
   MYJD_EMAIL=your_email@example.com
   MYJD_PASSWORD=your_password
   MYJD_DEVICE_NAME=your_device_name
   ```

### Step 3: Start Application

**Option A: Using Startup Script (Recommended)**

Double-click `start.bat` in the project folder. This will:
- Create virtual environment
- Install dependencies
- Start FlareSolverr (if Docker is installed)
- Launch the application

**Option B: Manual Setup**

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start FlareSolverr (if Docker installed)
cd docker
docker-compose up -d
cd ..

# Run application
python -m app.main
```

## Ubuntu/Linux Installation

### Step 1: Clone Repository

```bash
git clone https://github.com/relains/NSWGameScraper
cd NSWGameScraper
```

### Step 2: Install System Dependencies

```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install -y python3-pip python3-dev python3-venv docker.io docker-compose
```

### Step 3: Configure Services

1. Copy `.env.example` to `.env`
2. Edit `.env` with your configuration

### Step 4: Start Application

**Option A: Using Startup Script (Recommended)**

```bash
chmod +x start.sh
./start.sh
```

**Option B: Manual Setup**

```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start FlareSolverr
cd docker
docker-compose up -d
cd ..

# Run application
python3 -m app.main
```

## Service Configuration

### JDownloader2 Setup

1. Install JDownloader2 from [official website](https://jdownloader.org/)
2. Create MyJDownloader account at [my.jdownloader.org](https://my.jdownloader.org/)
3. Configure your JDownloader2:
   - Open JDownloader2 settings
   - Go to My.JDownloader section
   - Log in with your account
   - Note your device name
4. Add credentials to `.env`:
   ```
   MYJD_EMAIL=your_email@example.com
   MYJD_PASSWORD=your_password
   MYJD_DEVICE_NAME=your_device_name
   ```

**Note:** Local API connection (port 3129) is also supported but may have network restrictions.

### FlareSolverr Setup

FlareSolverr will start automatically via Docker when you run `start.bat` or `start.sh`.

To start it manually:
```bash
cd docker
docker-compose up -d
```

Check if it's running:
```bash
curl http://localhost:8191/health
```

## First Run

1. Application will open in a new window
2. The app will automatically check FlareSolverr and JDownloader2 connections
3. Go to **Search Games** tab
4. Enter a game name and search
5. Click **Download** on any game to see available options
6. Select desired components and click **Download Selected**
7. Check JDownloader2 - links should appear automatically
7. Click **Download** to add games to JDownloader2 queue

## Troubleshooting

### FlareSolverr Connection Error

```bash
# Check if Docker is running
docker ps

# View FlareSolverr logs
docker logs flaresolverr

# Restart FlareSolverr
docker-compose -f docker/docker-compose.yml restart flaresolverr
```

### Python Module Not Found

```bash
# Make sure virtual environment is activated
# Windows: venv\Scripts\activate
# Linux: source venv/bin/activate

# Reinstall dependencies
pip install --upgrade -r requirements.txt
```

### PyQt6 Display Issues on Linux

```bash
# Install additional dependencies
sudo apt-get install -y libxkbcommon-x11-0 libdbus-1-3
```

### JDownloader2 Connection Failed

- Verify JDownloader2 is running
- Check My.JDownloader credentials are correct
- Ensure device name matches your JDownloader2 device
- For local API: Check if port 3128 is accessible
- Check network connectivity

## Development

### Run Tests

```bash
pytest tests/ -v
```

### Code Style

```bash
black app/
flake8 app/
```

### Build Executable (Windows)

```bash
pip install pyinstaller
pyinstaller --onefile --windowed app/main.py
```

## Support

For issues or questions:
1. Check troubleshooting section above
2. Review logs in `logs/nswgame.log`
3. Open an issue on GitHub

## License

MIT License - See LICENSE file
