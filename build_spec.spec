# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for NSWGame Downloader
This creates a standalone executable for the application
"""

import sys
from pathlib import Path

block_cipher = None

# Base path
base_path = Path('.')

# Data files to include
datas = [
    # Include config schemas if any
    ('config', 'config'),
    # Include application resources (icons, etc)
    ('app/resources', 'app/resources'),
]

# Hidden imports that PyInstaller might miss
hiddenimports = [
    'PyQt6.QtCore',
    'PyQt6.QtGui',
    'PyQt6.QtWidgets',
    'myjdapi',
    'requests',
    'beautifulsoup4',
    'lxml',
    'pandas',
    'sqlalchemy',
    'aiohttp',
    'colorlog',
    'validators',
    'pydantic',
    'yaml',
]

a = Analysis(
    ['app/main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'numpy.distutils',
        'tkinter',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(
    a.pure,
    a.zipped_data,
    cipher=block_cipher
)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='NSWGameDownloader',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Set to False for GUI application
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='app/resources/app_icon.ico',  # Windows icon
)

# For macOS (optional)
if sys.platform == 'darwin':
    app = BUNDLE(
        exe,
        name='NSWGameDownloader.app',
        icon=None,
        bundle_identifier='com.nswgame.downloader',
    )
