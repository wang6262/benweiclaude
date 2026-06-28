"""工具注册与导出 —— 统一管理所有 Agent 工具"""

from tools.file_tools import ReadFileTool, WriteFileTool, EditFileTool
from tools.search_tools import GlobTool, GrepTool
from tools.bash_tool import BashTool
from tools.web_tools import WebFetchTool, WebSearchTool


__all__ = [
    "ReadFileTool",
    "WriteFileTool",
    "EditFileTool",
    "GlobTool",
    "GrepTool",
    "BashTool",
    "WebFetchTool",
    "WebSearchTool",
    "get_all_tools",
]


def get_all_tools() -> list:
    """返回所有工具实例的列表，供 Agent 使用。"""
    return [
        ReadFileTool(),
        WriteFileTool(),
        EditFileTool(),
        GlobTool(),
        GrepTool(),
        BashTool(),
        WebFetchTool(),
        WebSearchTool(),
    ]
