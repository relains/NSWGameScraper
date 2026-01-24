from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="nswgame-downloader",
    version="1.0.1",
    author="Rafał Stępień",
    description="Cross-platform GUI application for downloading games from nswgame.com via JDownloader2",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/relains/NSWGameScraper",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Development Status :: 3 - Alpha",
        "Intended Audience :: End Users/Desktop",
    ],
    python_requires=">=3.10",
    entry_points={
        "console_scripts": [
            "nswgame-downloader=app.main:main",
        ],
    },
    include_package_data=True,
)
