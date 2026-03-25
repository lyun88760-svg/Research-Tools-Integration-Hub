"""
Sync Tools Script
Run crawler to update tool information from GitHub
"""
import asyncio
import sys
import os
import sqlite3

# Add project path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.github_sync_service import GitHubSyncService


async def sync_all_tools():
    """Sync all tools from GitHub"""
    print("=" * 60)
    print("GitHub Tools Sync")
    print("=" * 60)

    # Get database path
    db_path = os.path.join(os.path.dirname(__file__), "data", "research_tools.db")

    # Show current tools
    print("\n[INFO] Current tools in database:")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT id, github_repo, current_version, github_stars, download_url FROM tools WHERE status = 'approved'")
    rows = cursor.fetchall()
    print("-" * 60)
    print(f"{'ID':<4} {'Repository':<30} {'Version':<15} {'Stars':<8} {'Download URL'}")
    print("-" * 60)
    for row in rows:
        version = row[2] if row[2] else "N/A"
        download = row[4] if row[4] else "N/A"
        print(f"{row[0]:<4} {row[1]:<30} {version:<15} {row[3]:<8} {download}")
    conn.close()

    print("\n" + "=" * 60)
    print("Starting sync...")
    print("=" * 60 + "\n")

    # Create sync service
    sync_service = GitHubSyncService()

    # Run sync
    result = await sync_service.sync_all_tools()

    # Show results
    print("\n" + "=" * 60)
    print("Sync Results")
    print("=" * 60)
    print(f"Total tools: {result['total']}")
    print(f"Success: {result['success']}")
    print(f"Failed: {result['failed']}")
    print(f"Timestamp: {result['timestamp']}")

    # Show detailed results
    print("\n[INFO] Detailed results:")
    print("-" * 60)
    for r in result['results']:
        status = "[OK]" if not r.get('error') else "[FAIL]"
        stars = r.get('stars', 0)
        version = r.get('version', 'N/A')
        download = r.get('download_url', 'N/A')
        if download and len(download) > 50:
            download = download[:50] + "..."
        error = r.get('error', '')
        print(f"{status} {r.get('github_repo', 'N/A'):<30} v:{version} stars:{stars} dl:{download} {error}")

    # Show updated tools
    print("\n" + "=" * 60)
    print("Updated tools in database:")
    print("=" * 60)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT id, github_repo, current_version, github_stars, github_forks, download_url FROM tools WHERE status = 'approved' ORDER BY id")
    rows = cursor.fetchall()
    print("-" * 60)
    print(f"{'ID':<4} {'Repository':<25} {'Version':<12} {'Stars':<10} {'Forks':<8} {'Download'}")
    print("-" * 60)
    for row in rows:
        download = row[5] if row[5] else "N/A"
        if download != "N/A" and len(download) > 25:
            download = download[:25] + "..."
        print(f"{row[0]:<4} {row[1]:<25} {row[2]:<12} {row[3]:<10} {row[4]:<8} {download}")
    conn.close()

    print("\n" + "=" * 60)
    print("Sync completed!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(sync_all_tools())
