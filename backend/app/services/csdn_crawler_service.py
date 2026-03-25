"""
CSDN 爬虫服务
用于爬取 CSDN 上的安装教程文章
"""
import httpx
import re
import asyncio
from typing import Optional, Dict, List
from bs4 import BeautifulSoup


class CSDNCrawlerService:
    """CSDN 爬虫服务"""

    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }

    async def search_tutorials(self, tool_name: str, max_results: int = 5, search_type: str = "install") -> List[Dict[str, str]]:
        """
        搜索 CSDN 上的教程文章

        Args:
            tool_name: 工具名称
            max_results: 最大返回结果数
            search_type: 搜索类型 "install"(安装) 或 "usage"(使用)

        Returns:
            [{title, url, description}, ...]
        """
        results = []

        # 根据类型构建搜索关键词
        if search_type == "install":
            search_keyword = f"{tool_name}+安装"
        else:
            search_keyword = f"{tool_name}+使用教程"

        # 构建搜索 URL (CSDN 博客搜索)
        search_url = f"https://so.csdn.net/so/search/s.do?p=1&q={search_keyword}&t=&l=&s=&f=&f1=&a="

        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(search_url, headers=self.headers)
                response.raise_for_status()

                soup = BeautifulSoup(response.text, "html.parser")

                # 查找搜索结果
                articles = soup.select("div.csdn-search-container div.search-list div.search-result")
                if not articles:
                    articles = soup.select("ul.search-list li")
                if not articles:
                    articles = soup.select("div.result-list div.result-item")

                for article in articles[:max_results]:
                    try:
                        # 提取标题和链接
                        link_elem = article.select_one("a") or article.select_one("h3 a")
                        if not link_elem:
                            continue

                        title = link_elem.get_text(strip=True)
                        url = link_elem.get("href", "")

                        if not url or not title:
                            continue

                        # 提取描述
                        desc_elem = article.select_one("p") or article.select_one("div.description")
                        description = desc_elem.get_text(strip=True) if desc_elem else ""

                        if title and url:
                            results.append({
                                "title": title[:200],
                                "url": url,
                                "description": description[:500] if description else ""
                            })
                    except Exception:
                        continue

        except Exception as e:
            print(f"CSDN search error for {tool_name}: {e}")

        return results

    async def get_article_content(self, url: str) -> Dict[str, Optional[str]]:
        """
        获取 CSDN 文章详细内容

        Args:
            url: 文章 URL

        Returns:
            {title, content, author, publish_date, tags}
        """
        if not url or "csdn.net" not in url:
            return {
                "title": None,
                "content": None,
                "author": None,
                "publish_date": None,
                "tags": [],
                "error": "Invalid CSDN URL"
            }

        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(url, headers=self.headers)
                response.raise_for_status()

                soup = BeautifulSoup(response.text, "html.parser")

                # 提取标题
                title_elem = soup.select_one("h1.title-content") or soup.select_one("h1")
                title = title_elem.get_text(strip=True) if title_elem else ""

                # 提取作者
                author_elem = soup.select_one("a.nick-name") or soup.select_one("span.name")
                author = author_elem.get_text(strip=True) if author_elem else ""

                # 提取发布日期
                date_elem = soup.select_one("span.time") or soup.select_one("date")
                publish_date = date_elem.get_text(strip=True) if date_elem else ""

                # 提取标签
                tags = []
                tag_elems = soup.select("div.tags a") or soup.select("span.tag")
                for tag in tag_elems:
                    tag_text = tag.get_text(strip=True)
                    if tag_text:
                        tags.append(tag_text)

                # 提取文章内容 (移除脚本和样式)
                for tag in soup(["script", "style", "nav", "footer", "header"]):
                    tag.decompose()

                # 获取主要内容区域
                content_elem = (
                    soup.select_one("div.article_content") or
                    soup.select_one("div.md_content") or
                    soup.select_one("article") or
                    soup.select_one("main")
                )

                content = ""
                if content_elem:
                    # 获取文本内容，保留段落
                    paragraphs = content_elem.find_all("p")
                    code_blocks = content_elem.find_all("pre")

                    # 先添加代码块
                    for code in code_blocks[:10]:  # 限制代码块数量
                        code_text = code.get_text(strip=True)
                        if code_text:
                            content += f"\n```\n{code_text}\n```\n"

                    # 再添加段落
                    for p in paragraphs:
                        text = p.get_text(strip=True)
                        if text and len(text) > 10:  # 过滤太短的文本
                            content += f"\n{text}\n"

                return {
                    "title": title[:200] if title else None,
                    "content": content[:10000] if content else None,  # 限制内容长度
                    "author": author,
                    "publish_date": publish_date,
                    "tags": tags[:10],
                    "error": None
                }

        except httpx.TimeoutException:
            return {
                "title": None,
                "content": None,
                "author": None,
                "publish_date": None,
                "tags": [],
                "error": "Request timeout"
            }
        except Exception as e:
            return {
                "title": None,
                "content": None,
                "author": None,
                "publish_date": None,
                "tags": [],
                "error": f"Error: {str(e)}"
            }

    async def search_and_get_best_tutorial(self, tool_name: str) -> Optional[Dict[str, str]]:
        """
        搜索并获取最佳教程

        Args:
            tool_name: 工具名称

        Returns:
            {title, url, content, description} or None
        """
        # 搜索教程
        search_results = await self.search_tutorials(tool_name)

        if not search_results:
            return None

        # 获取第一个结果的详细内容
        best_result = search_results[0]
        content = await self.get_article_content(best_result["url"])

        if content.get("error") or not content.get("content"):
            # 如果获取失败，返回搜索结果的基本信息
            return {
                "title": best_result["title"],
                "url": best_result["url"],
                "content": best_result.get("description", ""),
                "description": best_result.get("description", "")
            }

        return {
            "title": content.get("title") or best_result["title"],
            "url": best_result["url"],
            "content": content.get("content", ""),
            "description": best_result.get("description", ""),
            "author": content.get("author"),
            "publish_date": content.get("publish_date"),
            "tags": content.get("tags", [])
        }

    async def search_both_tutorials(self, tool_name: str) -> Dict[str, Optional[Dict[str, str]]]:
        """
        同时搜索安装教程和使用教程

        Args:
            tool_name: 工具名称

        Returns:
            {
                "install": {title, url, content} or None,
                "usage": {title, url, content} or None
            }
        """
        result = {"install": None, "usage": None}

        # 并行搜索安装和使用教程
        install_task = self.search_and_get_best_tutorial(tool_name, "install")
        usage_task = self.search_and_get_best_tutorial(tool_name, "usage")

        install_result, usage_result = await asyncio.gather(install_task, usage_task)

        result["install"] = install_result
        result["usage"] = usage_result

        return result

    async def search_and_get_best_tutorial(self, tool_name: str, search_type: str = "install") -> Optional[Dict[str, str]]:
        """
        搜索并获取最佳教程

        Args:
            tool_name: 工具名称
            search_type: 搜索类型 "install"(安装) 或 "usage"(使用)

        Returns:
            {title, url, content, description} or None
        """
        # 搜索教程
        search_results = await self.search_tutorials(tool_name, search_type=search_type)

        if not search_results:
            return None

        # 获取第一个结果的详细内容
        best_result = search_results[0]
        content = await self.get_article_content(best_result["url"])

        if content.get("error") or not content.get("content"):
            # 如果获取失败，返回搜索结果的基本信息
            return {
                "title": best_result["title"],
                "url": best_result["url"],
                "content": best_result.get("description", ""),
                "description": best_result.get("description", "")
            }

        return {
            "title": content.get("title") or best_result["title"],
            "url": best_result["url"],
            "content": content.get("content", ""),
            "description": best_result.get("description", ""),
            "author": content.get("author"),
            "publish_date": content.get("publish_date"),
            "tags": content.get("tags", [])
        }


# 单例实例
csdn_crawler_service = CSDNCrawlerService()


async def search_csdn_tutorials(tool_name: str, max_results: int = 5) -> List[Dict[str, str]]:
    """搜索 CSDN 教程的便捷函数"""
    return await csdn_crawler_service.search_tutorials(tool_name, max_results)


async def get_csdn_article(url: str) -> Dict[str, Optional[str]]:
    """获取 CSDN 文章内容的便捷函数"""
    return await csdn_crawler_service.get_article_content(url)


async def fetch_csdn_tutorial(tool_name: str) -> Optional[Dict[str, str]]:
    """获取最佳 CSDN 教程的便捷函数"""
    return await csdn_crawler_service.search_and_get_best_tutorial(tool_name)
