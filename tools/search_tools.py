"""搜索工具 —— Glob 文件名搜索、Grep 内容搜索"""

import re
from pathlib import Path
from typing import Optional, Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field


class GlobInput(BaseModel):
    """Glob 工具的参数 schema"""
    pattern: str = Field(description="要匹配的 glob 模式，如 '**/*.py'、'src/**/*.ts'")
    path: Optional[str] = Field(default=None, description="搜索的起始目录，默认为当前工作目录")


class GlobTool(BaseTool):
    """按 glob 模式搜索文件，返回匹配的文件路径列表。"""
    name: str = "Glob"
    description: str = "按文件名模式搜索文件。支持 glob 模式，如 '**/*.py'（所有 Python 文件）、'src/**/*.tsx'（src 下所有 TSX 文件）。"
    args_schema: Type[BaseModel] = GlobInput

    def _run(self, pattern: str, path: Optional[str] = None) -> str:
        base = Path(path) if path else Path.cwd()
        if not base.exists():
            return f"错误: 目录不存在 —— {base}"
        try:
            matches = sorted(base.glob(pattern))
            # 过滤掉常见的忽略目录
            ignore_dirs = {".git", "__pycache__", ".venv", "venv", "node_modules", ".idea", ".vscode"}
            filtered = [
                str(m) for m in matches
                if not any(ig in m.parts for ig in ignore_dirs)
            ]
            if not filtered:
                return f"未找到匹配 '{pattern}' 的文件（已过滤隐藏/缓存目录）"
            return "\n".join(filtered)
        except Exception as e:
            return f"错误: Glob 搜索失败 —— {e}"


class GrepInput(BaseModel):
    """Grep 工具的参数 schema"""
    pattern: str = Field(description="要搜索的正则表达式模式")
    path: Optional[str] = Field(default=None, description="搜索的目录，默认为当前工作目录")
    glob: Optional[str] = Field(default=None, description="按文件名过滤，如 '*.py'")
    output_mode: Optional[str] = Field(
        default="content", description="输出模式: 'content'(显示匹配行), 'files_with_matches'(仅文件路径), 'count'(匹配计数)"
    )
    context_lines: Optional[int] = Field(default=0, description="匹配行前后各显示的上下文行数（-C 参数）")
    case_sensitive: bool = Field(default=True, description="是否区分大小写")


class GrepTool(BaseTool):
    """按正则表达式搜索文件内容，类似 ripgrep。支持上下文行、文件名过滤、大小写敏感等。"""
    name: str = "Grep"
    description: str = (
        "按正则表达式搜索文件内容。支持 context_lines（上下文行数）、glob（文件名过滤）、"
        "output_mode（输出模式: content/file_with_matches/count）、case_sensitive 等参数。"
    )
    args_schema: Type[BaseModel] = GrepInput

    def _run(
        self,
        pattern: str,
        path: Optional[str] = None,
        glob: Optional[str] = None,
        output_mode: str = "content",
        context_lines: int = 0,
        case_sensitive: bool = True,
    ) -> str:
        base = Path(path) if path else Path.cwd()
        if not base.exists():
            return f"错误: 目录不存在 —— {base}"

        flags = 0 if case_sensitive else re.IGNORECASE
        try:
            regex = re.compile(pattern, flags)
        except re.error as e:
            return f"错误: 无效的正则表达式 —— {e}"

        ignore_dirs = {".git", "__pycache__", ".venv", "venv", "node_modules", ".idea", ".vscode"}
        # 确定要搜索的文件
        if glob:
            candidates = sorted(base.rglob(glob))
        else:
            candidates = sorted(base.rglob("*"))

        results: list[str] = []
        file_count = 0

        for file_path in candidates:
            if not file_path.is_file():
                continue
            if any(ig in file_path.parts for ig in ignore_dirs):
                continue

            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    lines = f.readlines()
            except (OSError, PermissionError):
                continue

            match_count = 0
            file_results: list[str] = []

            for line_num, line in enumerate(lines, start=1):
                if regex.search(line):
                    match_count += 1
                    if output_mode == "content":
                        # 添加上下文行
                        start_ctx = max(0, line_num - context_lines - 1)
                        end_ctx = min(len(lines), line_num + context_lines)
                        ctx_lines = []
                        for ctx_i in range(start_ctx, end_ctx):
                            marker = ":" if ctx_i == line_num - 1 else "-"
                            ctx_lines.append(f"{file_path}:{ctx_i + 1}{marker}{lines[ctx_i].rstrip()}")
                        file_results.append("\n".join(ctx_lines))
                    elif output_mode == "count":
                        pass  # 只计数，不记录内容

            if match_count > 0:
                file_count += 1
                if output_mode == "content":
                    results.extend(file_results)
                elif output_mode == "files_with_matches":
                    results.append(str(file_path))
                elif output_mode == "count":
                    results.append(f"{file_path}: {match_count} 处匹配")

        if not results:
            return f"未找到匹配 '{pattern}' 的内容"

        # 限制输出行数，避免撑爆上下文
        max_output = 200
        if len(results) > max_output:
            results = results[:max_output]
            results.append(f"... (输出被截断，共 {file_count} 个文件有匹配，仅显示前 {max_output} 条)")

        return "\n".join(results)
