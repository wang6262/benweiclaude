"""网络工具 —— WebFetch（网页抓取）、WebSearch（网络搜索）"""

import re
from typing import Optional, Type

import requests
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field


class WebFetchInput(BaseModel):
    """WebFetch 工具的参数 schema"""
    url: str = Field(description="要抓取的完整 URL（必须以 http:// 或 https:// 开头）")
    prompt: Optional[str] = Field(default=None, description="可选：从页面内容中提取特定信息的提示")


class WebFetchTool(BaseTool):
    """获取网页内容，将 HTML 转为纯文本后返回。用于读取文档、API 响应等。"""
    name: str = "WebFetch"
    description: str = "获取指定 URL 的网页内容，自动将 HTML 转为纯文本。可用作读取在线文档或 API。"
    args_schema: Type[BaseModel] = WebFetchInput

    def _run(self, url: str, prompt: Optional[str] = None) -> str:
        if not url.startswith(("http://", "https://")):
            return "错误: URL 必须以 http:// 或 https:// 开头"

        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (compatible; LangChainBot/1.0)"
            }
            resp = requests.get(url, headers=headers, timeout=15, allow_redirects=True)
            resp.raise_for_status()

            # 简单的 HTML → 纯文本转换
            html = resp.text
            # 移除 script 和 style 标签及其内容
            html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
            html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
            # 移除 HTML 标签
            text = re.sub(r'<[^>]+>', ' ', html)
            # 清理空白
            text = re.sub(r'[ \t]+', ' ', text)
            text = re.sub(r'\n\s*\n', '\n\n', text)
            text = text.strip()

            if len(text) > 8000:
                text = text[:8000] + "\n\n... (内容被截断)"

            if not text:
                return f"网页内容为空或无法解析: {url}"

            return f"[{url}]\n\n{text}"

        except requests.Timeout:
            return f"错误: 请求超时 —— {url}"
        except requests.RequestException as e:
            return f"错误: 请求失败 —— {e}"
        except Exception as e:
            return f"错误: 抓取失败 —— {e}"


class WebSearchInput(BaseModel):
    """WebSearch 工具的参数 schema"""
    query: str = Field(description="搜索查询关键词")
    num_results: int = Field(default=5, description="返回的结果数量，默认 5 条")


class WebSearchTool(BaseTool):
    """网络搜索工具。使用 DuckDuckGo 进行搜索（免费，无需 API key）。"""
    name: str = "WebSearch"
    description: str = "在网络上搜索信息。使用 DuckDuckGo 搜索引擎，适合获取最新资料和文档。"
    args_schema: Type[BaseModel] = WebSearchInput

    def _run(self, query: str, num_results: int = 5) -> str:
        try:
            # 使用 DuckDuckGo 的 HTML 搜索（非 API，免 key）
            url = "https://html.duckduckgo.com/html/"
            resp = requests.post(
                url,
                data={"q": query, "b": ""},
                headers={"User-Agent": "Mozilla/5.0 (compatible; LangChainBot/1.0)"},
                timeout=15,
            )
            resp.raise_for_status()

            # 解析搜索结果
            html = resp.text
            # 提取结果链接和标题
            link_pattern = re.compile(
                r'<a[^>]*class="result__a"[^>]*href="([^"]*)"[^>]*>(.*?)</a>',
                re.DOTALL | re.IGNORECASE
            )
            snippet_pattern = re.compile(
                r'<a[^>]*class="result__snippet"[^>]*>(.*?)</a>',
                re.DOTALL | re.IGNORECASE
            )

            links = link_pattern.findall(html)
            snippets = snippet_pattern.findall(html)

            if not links:
                return f"未找到关于 '{query}' 的搜索结果"

            results = []
            for i, (href, title) in enumerate(links[:num_results], start=1):
                title_clean = re.sub(r'<[^>]+>', '', title).strip()
                snippet_clean = ""
                if i - 1 < len(snippets):
                    snippet_clean = re.sub(r'<[^>]+>', '', snippets[i - 1]).strip()
                results.append(f"{i}. **{title_clean}**\n   {snippet_clean}\n   {href}")

            return f"搜索: {query}\n\n" + "\n\n".join(results)

        except requests.RequestException as e:
            return f"错误: 搜索请求失败 —— {e}"
        except Exception as e:
            return f"错误: 搜索失败 —— {e}"
