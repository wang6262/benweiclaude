"""Bash 命令执行工具 —— 在 Shell 中执行命令并返回结果"""

import subprocess
from typing import Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field


class BashInput(BaseModel):
    """Bash 工具的参数 schema"""
    command: str = Field(description="要执行的 shell 命令")
    timeout: int = Field(default=120, description="命令超时时间（秒），默认 120 秒")


class BashTool(BaseTool):
    """执行 Shell 命令并返回 stdout 和 stderr。Windows 下使用 cmd.exe，Unix 下使用 bash。"""
    name: str = "Bash"
    description: str = (
        "执行 Shell 命令并返回输出。支持任意命令行工具。"
        "命令有 120 秒超时限制。执行前会打印完整命令。"
        "Windows 下使用 cmd.exe 执行，Unix 下使用 bash。"
    )
    args_schema: Type[BaseModel] = BashInput

    def _run(self, command: str, timeout: int = 120) -> str:
        # 打印即将执行的命令，让用户看到
        print(f"\n[执行命令] {command}")

        try:
            # Windows 下使用 cmd，Unix 下使用 bash
            if subprocess.sys.platform == "win32":
                proc = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    encoding="utf-8",
                    errors="replace",
                )
            else:
                proc = subprocess.run(
                    ["bash", "-c", command],
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                )

            output_parts = []
            if proc.stdout.strip():
                output_parts.append(proc.stdout.strip())
            if proc.stderr.strip():
                output_parts.append(f"[stderr]\n{proc.stderr.strip()}")

            if not output_parts:
                return f"命令执行完成（退出码: {proc.returncode}），无输出"

            return "\n".join(output_parts)

        except subprocess.TimeoutExpired:
            return f"错误: 命令执行超时（{timeout} 秒） —— {command}"
        except FileNotFoundError:
            return f"错误: 命令或程序未找到 —— {command}"
        except Exception as e:
            return f"错误: 命令执行失败 —— {e}"
