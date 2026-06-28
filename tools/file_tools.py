"""文件操作工具 —— ReadFile、WriteFile、EditFile"""

import os
from pathlib import Path
from typing import Optional, Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field


class ReadFileInput(BaseModel):
    """ReadFile 工具的参数 schema"""
    file_path: str = Field(description="要读取的文件绝对路径")
    offset: int = Field(default=0, description="起始行号（从 0 开始）")
    limit: Optional[int] = Field(default=None, description="最多读取的行数，不指定则读取全部")


class ReadFileTool(BaseTool):
    """读取文件内容，返回带行号的内容。支持指定起始行和行数限制。"""
    name: str = "ReadFile"
    description: str = "读取指定文件的内容，返回带行号的文本。支持 offset（起始行）和 limit（行数限制）参数。"
    args_schema: Type[BaseModel] = ReadFileInput

    def _run(self, file_path: str, offset: int = 0, limit: Optional[int] = None) -> str:
        path = Path(file_path)
        if not path.exists():
            return f"错误: 文件不存在 —— {file_path}"
        if path.is_dir():
            return f"错误: 路径是目录而非文件 —— {file_path}"
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
            total = len(lines)
            if offset >= total:
                return f"错误: offset={offset} 超出文件总行数 {total}"
            selected = lines[offset:] if limit is None else lines[offset:offset + limit]
            # 构建带行号的输出
            result = []
            for i, line in enumerate(selected, start=offset + 1):
                result.append(f"{i}\t{line.rstrip()}")
            return "\n".join(result)
        except Exception as e:
            return f"错误: 读取文件失败 —— {e}"


class WriteFileInput(BaseModel):
    """WriteFile 工具的参数 schema"""
    file_path: str = Field(description="要写入的文件绝对路径")
    content: str = Field(description="要写入的完整文件内容")


class WriteFileTool(BaseTool):
    """创建或覆盖文件。会覆盖整个文件，使用时请谨慎。"""
    name: str = "WriteFile"
    description: str = "创建新文件或覆盖已有文件。注意：会覆盖整个文件内容，请确保内容完整。"
    args_schema: Type[BaseModel] = WriteFileInput

    def _run(self, file_path: str, content: str) -> str:
        path = Path(file_path)
        try:
            # 确保父目录存在
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            return f"文件已写入: {file_path} ({len(content)} 字符)"
        except Exception as e:
            return f"错误: 写入文件失败 —— {e}"


class EditFileInput(BaseModel):
    """EditFile 工具的参数 schema"""
    file_path: str = Field(description="要编辑的文件绝对路径")
    old_string: str = Field(description="要替换的原始字符串（必须在文件中唯一匹配）")
    new_string: str = Field(description="替换后的新字符串")
    replace_all: bool = Field(default=False, description="是否替换所有匹配项（默认只替换第一个）")


class EditFileTool(BaseTool):
    """精确字符串替换，用于修改已有文件的特定部分。
    old_string 必须在文件中唯一（或使用 replace_all=True），否则操作失败。
    """
    name: str = "EditFile"
    description: str = (
        "精确编辑文件：将文件中的 old_string 替换为 new_string。"
        "old_string 必须在文件中唯一匹配。设置 replace_all=True 可替换所有匹配项。"
    )
    args_schema: Type[BaseModel] = EditFileInput

    def _run(self, file_path: str, old_string: str, new_string: str, replace_all: bool = False) -> str:
        path = Path(file_path)
        if not path.exists():
            return f"错误: 文件不存在 —— {file_path}"
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()

            if old_string not in content:
                return f"错误: 未找到要替换的字符串。请确认 old_string 与文件内容完全一致。"

            count = content.count(old_string)
            if count > 1 and not replace_all:
                return (
                    f"错误: old_string 在文件中出现了 {count} 次，不是唯一匹配。"
                    f"请提供更多上下文使匹配唯一，或设置 replace_all=True 替换全部。"
                )

            new_content = content.replace(old_string, new_string) if replace_all else content.replace(old_string, new_string, 1)

            with open(path, "w", encoding="utf-8") as f:
                f.write(new_content)

            replaced_count = count if replace_all else 1
            return f"文件已编辑: {file_path}（替换了 {replaced_count} 处）"
        except Exception as e:
            return f"错误: 编辑文件失败 —— {e}"
