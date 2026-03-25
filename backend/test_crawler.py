"""
Crawler Function Test Script
Test GitHub API crawling functionality
"""
import asyncio
import sys
import os

# Add project path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.github_sync_service import GitHubAPIClient


async def test_github_api():
    """Test GitHub API crawling"""
    print("=" * 50)
    print("GitHub Crawler Function Test")
    print("=" * 50)

    # Create GitHub API client
    client = GitHubAPIClient()

    # Test repositories
    test_repos = [
        ("torvalds", "linux"),        # Linux kernel
        ("microsoft", "typescript"), # TypeScript
        ("python", "cpython"),       # Python
    ]

    for owner, repo in test_repos:
        print(f"\n[TEST] Repository: {owner}/{repo}")
        print("-" * 30)

        try:
            # 1. Get repo basic info
            print("Fetching repo info...")
            repo_info = await client.get_repo_info(owner, repo)
            print(f"   Stars: {repo_info['stargazers_count']:,}")
            print(f"   Forks: {repo_info['forks_count']:,}")
            print(f"   Watchers: {repo_info['watchers_count']:,}")
            print(f"   Last push: {repo_info['pushed_at']}")

            # 2. Get latest release
            print("\nFetching latest release...")
            release = await client.get_latest_release(owner, repo)
            if release:
                print(f"   Tag: {release['tag_name']}")
                print(f"   Published: {release['published_at']}")
                if release['assets']:
                    print(f"   Download assets: {len(release['assets'])}")
                    download_url = client.get_download_url(release)
                    if download_url:
                        print(f"   Download URL: {download_url[:60]}...")
            else:
                print("   No release found (may have tags only)")

                # Get tag
                print("\nFetching latest tag...")
                tag = await client.get_latest_tag(owner, repo)
                if tag:
                    print(f"   Latest Tag: {tag}")

            print(f"\n[OK] {owner}/{repo} - Test passed!")

        except Exception as e:
            print(f"\n[FAIL] {owner}/{repo} - Error: {e}")

        # Rate limiting wait
        await asyncio.sleep(1)

    print("\n" + "=" * 50)
    print("Test completed!")
    print("=" * 50)


async def test_official_url_crawl():
    """Test official website crawling"""
    print("\n\n" + "=" * 50)
    print("Official Website Test (requires Playwright)")
    print("=" * 50)

    try:
        from playwright.async_api import async_playwright
        print("\n[OK] Playwright is installed")

        # Test URLs
        test_urls = [
            "https://www.python.org/",
            "https://nodejs.org/",
        ]

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()

            for url in test_urls:
                print(f"\n[TEST] Website: {url}")
                try:
                    await page.goto(url, timeout=10000)
                    title = await page.title()
                    print(f"   Page title: {title}")
                    print(f"   [OK] Website accessible")
                except Exception as e:
                    print(f"   [FAIL] Access error: {e}")

            await browser.close()

    except ImportError:
        print("\n[WARN] Playwright not installed, skipping website test")
        print("   Install with: pip install playwright && playwright install chromium")
    except Exception as e:
        print(f"\n[FAIL] Playwright test error: {e}")


if __name__ == "__main__":
    print("Starting crawler function test...\n")

    # Test GitHub API
    asyncio.run(test_github_api())

    # Test website crawling
    asyncio.run(test_official_url_crawl())
