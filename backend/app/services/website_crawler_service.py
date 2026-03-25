"""
官网爬虫服务
用于爬取工具官网的描述、教程等信息
"""
import httpx
from bs4 import BeautifulSoup
from typing import Optional, Dict, List
import re
import asyncio


class WebsiteCrawlerService:
    """官网爬虫服务"""

    def __init__(self, timeout: int = 30):
        self.timeout = timeout

    async def crawl(self, url: str) -> Dict[str, Optional[str]]:
        """
        爬取官网内容

        Args:
            url: 官网 URL

        Returns:
            包含 title, description, content 等信息的字典
        """
        if not url:
            return {
                "title": None,
                "description": None,
                "content": None,
                "logo_url": None,
                "error": "No URL provided"
            }

        # 确保 URL 有协议
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                follow_redirects=True,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                }
            ) as client:
                response = await client.get(url)
                response.raise_for_status()

                html = response.text
                soup = BeautifulSoup(html, "html.parser")

                # 提取标题
                title = self._extract_title(soup)

                # 提取描述
                description = self._extract_description(soup, html)

                # 提取主要内容
                content = self._extract_content(soup)

                # 提取 logo
                logo_url = await self._extract_logo(soup, url)

                return {
                    "title": title,
                    "description": description,
                    "content": content,
                    "logo_url": logo_url,
                    "error": None
                }

        except httpx.TimeoutException:
            return {
                "title": None,
                "description": None,
                "content": None,
                "logo_url": None,
                "error": "Request timeout"
            }
        except httpx.HTTPError as e:
            return {
                "title": None,
                "description": None,
                "content": None,
                "logo_url": None,
                "error": f"HTTP error: {str(e)}"
            }
        except Exception as e:
            return {
                "title": None,
                "description": None,
                "content": None,
                "logo_url": None,
                "error": f"Error: {str(e)}"
            }

    def _extract_title(self, soup: BeautifulSoup) -> Optional[str]:
        """提取页面标题"""
        # 尝试从 meta 标签获取
        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content"):
            return og_title["content"]

        # 从 title 标签获取
        title_tag = soup.find("title")
        if title_tag:
            return title_tag.get_text().strip()

        return None

    def _extract_description(self, soup: BeautifulSoup, html: str) -> Optional[str]:
        """提取页面描述"""
        # 尝试从 meta 标签获取
        meta_desc = soup.find("meta", attrs={"name": "description"})
        if meta_desc and meta_desc.get("content"):
            return meta_desc["content"]

        og_desc = soup.find("meta", property="og:description")
        if og_desc and og_desc.get("content"):
            return og_desc["content"]

        # 从第一个段落提取
        first_p = soup.find("p")
        if first_p:
            text = first_p.get_text().strip()
            if len(text) > 20:
                return text[:500]

        return None

    def _extract_content(self, soup: BeautifulSoup) -> Optional[str]:
        """提取主要内容"""
        # 移除不需要的元素
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        # 尝试获取 main 或 article 内容
        main_content = soup.find("main") or soup.find("article") or soup.find("div", class_=re.compile(r"content|main"))

        if main_content:
            # 获取文本内容，保留段落
            paragraphs = main_content.find_all("p")
            if paragraphs:
                content = "\n\n".join([p.get_text().strip() for p in paragraphs if p.get_text().strip()])
                return content[:5000] if content else None

        # 备选：从 body 获取
        body = soup.find("body")
        if body:
            paragraphs = body.find_all("p")
            if paragraphs:
                content = "\n\n".join([p.get_text().strip() for p in paragraphs if p.get_text().strip()])
                return content[:5000] if content else None

        return None

    async def _extract_logo(self, soup: BeautifulSoup, base_url: str) -> Optional[str]:
        """提取网站 logo"""
        # 从 link 标签获取
        icon_link = soup.find("link", rel=re.compile(r"icon|apple-touch-icon"))
        if icon_link and icon_link.get("href"):
            href = icon_link["href"]
            if href.startswith("//"):
                return "https:" + href
            elif href.startswith("/"):
                from urllib.parse import urlparse
                parsed = urlparse(base_url)
                return f"{parsed.scheme}://{parsed.netloc}{href}"
            return href

        # 从 meta 标签获取
        og_image = soup.find("meta", property="og:image")
        if og_image and og_image.get("content"):
            href = og_image["content"]
            if href.startswith("//"):
                return "https:" + href
            return href

        # 尝试常见的 logo 路径
        common_paths = ["/logo.png", "/logo.svg", "/logo.jpg", "/images/logo.png", "/assets/logo.png"]
        from urllib.parse import urlparse

        parsed = urlparse(base_url)
        base = f"{parsed.scheme}://{parsed.netloc}"

        for path in common_paths:
            try:
                async with httpx.AsyncClient(timeout=5) as client:
                    response = await client.head(base + path)
                    if response.status_code == 200:
                        return base + path
            except:
                continue

        return None


# 单例实例
website_crawler_service = WebsiteCrawlerService()


async def crawl_website(url: str) -> Dict[str, Optional[str]]:
    """
    爬取网站内容的便捷函数
    """
    return await website_crawler_service.crawl(url)
