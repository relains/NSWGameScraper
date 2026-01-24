"""
Example script demonstrating JDownloader2 post-processing features.

This script shows how to:
1. Query JDownloader2 LinkGrabber for added links
2. Remove offline/inactive links
3. Normalize duplicate files by size for multi-source downloading

Usage:
    python examples/jdownloader_postprocessing_demo.py
"""

import sys
import os
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.jdownloader_client import JDownloaderClient
from app.utils import logger


def main():
    """Demonstrate JDownloader2 post-processing features."""
    
    # Load configuration (you can also pass credentials directly)
    from dotenv import load_dotenv
    load_dotenv()
    
    # Initialize JDownloader client
    jd_client = JDownloaderClient(
        email=os.getenv('MYJD_EMAIL', ''),
        password=os.getenv('MYJD_PASSWORD', ''),
        local_url=os.getenv('JDOWNLOADER_LOCAL_URL', 'http://localhost:3128'),
        device_name=os.getenv('MYJD_DEVICE_NAME')
    )
    
    print("\n" + "="*60)
    print("JDownloader2 Post-Processing Demo")
    print("="*60 + "\n")
    
    # Check connection
    print("1. Checking JDownloader2 connection...")
    if not jd_client.health_check():
        print("   ❌ Failed to connect to JDownloader2")
        print("   Please ensure JDownloader2 is running and configured correctly.")
        return
    print("   ✓ Connected to JDownloader2\n")
    
    # Query LinkGrabber
    print("2. Querying LinkGrabber for packages and links...")
    try:
        packages = jd_client.query_linkgrabber()
        print(f"   ✓ Found {len(packages)} package(s) in LinkGrabber\n")
        
        # Display package information
        for idx, pkg_data in enumerate(packages, 1):
            package = pkg_data.get('package', {})
            links = pkg_data.get('links', [])
            
            print(f"   Package {idx}: {package.get('name', 'Unknown')}")
            print(f"   - Total links: {len(links)}")
            
            # Count by availability
            online = sum(1 for link in links if link.get('availability') == 'ONLINE')
            offline = sum(1 for link in links if link.get('availability') in ['OFFLINE', 'TEMP_OFFLINE'])
            unknown = sum(1 for link in links if link.get('availability') not in ['ONLINE', 'OFFLINE', 'TEMP_OFFLINE'])
            
            print(f"   - Online: {online}, Offline: {offline}, Unknown: {unknown}")
            
            # Find duplicate sizes
            sizes = {}
            for link in links:
                size = link.get('bytesTotal', 0)
                if size > 0:
                    sizes[size] = sizes.get(size, 0) + 1
            
            duplicates = sum(count for count in sizes.values() if count > 1)
            if duplicates > 0:
                print(f"   - Files with duplicate sizes: {duplicates}")
            print()
        
    except Exception as e:
        print(f"   ❌ Failed to query LinkGrabber: {e}\n")
        return
    
    # Remove offline links
    if any(pkg_data.get('links', []) for pkg_data in packages):
        print("3. Removing offline/inactive links...")
        try:
            removed = jd_client.remove_offline_links()
            if removed > 0:
                print(f"   ✓ Removed {removed} offline link(s)\n")
            else:
                print("   ✓ No offline links found\n")
        except Exception as e:
            print(f"   ⚠ Warning: Failed to remove offline links: {e}\n")
    
    # Normalize duplicate files
    if any(pkg_data.get('links', []) for pkg_data in packages):
        print("4. Normalizing duplicate files by size...")
        try:
            stats = jd_client.normalize_duplicate_files_by_size()
            print(f"   ✓ Processed {stats['packages_processed']} package(s)")
            if stats['files_renamed'] > 0:
                print(f"   ✓ Renamed {stats['files_renamed']} file(s) for multi-source downloading\n")
            else:
                print("   ✓ No duplicate files found to normalize\n")
        except Exception as e:
            print(f"   ⚠ Warning: Failed to normalize files: {e}\n")
    
    print("="*60)
    print("Demo completed successfully!")
    print("="*60 + "\n")
    
    print("What happened:")
    print("- Queried all packages and links from JDownloader2 LinkGrabber")
    print("- Removed any offline or temporarily offline links")
    print("- Identified files with identical sizes within each package")
    print("- Renamed duplicate files to have matching names")
    print("- JDownloader2 can now use multi-source downloading for these files!")
    print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user.")
    except Exception as e:
        logger.error(f"Demo failed: {e}")
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()
