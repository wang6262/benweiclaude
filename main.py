"""
CLI 入口 —— 交互式编程助手命令行界面。

特性：
- 内置命令：/model、/clear、/exit、/help
- Rich 渲染 Markdown 输出
- 模型热切换（保留对话历史）
- 自动检测终端：真实 Windows 控制台用 prompt_toolkit，否则降级为 input()

用法：
    python main.py              # 默认 deepseek
    python main.py --model qwen # 指定模型
"""

import argparse
import sys
from pathlib import Path

# 将项目根目录加入 Python 路径，确保模块导入正确
sys.path.insert(0, str(Path(__file__).resolve().parent))

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from agent import CodeAgent
from config import Config
from model_manager import ModelManager


# ---- Rich 控制台 ----
console = Console(highlight=False)


# ---- 终端适配：优先 prompt_toolkit，失败则降级为 input() ----

def _create_pt_session():
    """尝试创建 prompt_toolkit 会话，失败返回 None。"""
    try:
        from prompt_toolkit import PromptSession
        from prompt_toolkit.key_binding import KeyBindings
        from prompt_toolkit.styles import Style
    except ImportError:
        return None

    bindings = KeyBindings()

    @bindings.add("escape", "enter")
    def _(event):
        """Alt+Enter 插入换行。"""
        event.current_buffer.insert_text("\n")

    style = Style.from_dict({"prompt": "bold #00aa00"})

    try:
        return PromptSession(
            key_bindings=bindings,
            style=style,
            multiline=False,
            message=[("class:prompt", ">>> ")],
        )
    except Exception:
        return None


# ---- 内置命令处理 ----

def handle_builtin_command(user_input: str, agent: CodeAgent) -> tuple[bool, str]:
    """处理内置命令。返回 (是否已处理, 输出信息)。"""
    parts = user_input.strip().split(maxsplit=1)
    cmd = parts[0].lower()
    arg = parts[1] if len(parts) > 1 else ""

    if cmd == "/model":
        if not arg:
            models = agent.model_manager.list_models()
            lines = []
            for m in models:
                marker = " [当前]" if m["key"] == agent.model_manager.current else ""
                status = "已配置" if m["available"] else "未配置（缺少 API Key）"
                lines.append(f"  {m['key']:15s} {m['name']:25s} {m['model_id']:20s} {status}{marker}")
            return True, "可用模型:\n" + "\n".join(lines)
        else:
            result = agent.switch_model(arg)
            return True, result

    elif cmd == "/clear":
        agent.clear_memory()
        return True, "对话历史已清除，开始新对话。"

    elif cmd in ("/exit", "/quit"):
        console.print("[bold yellow]再见！[/bold yellow]")
        sys.exit(0)

    elif cmd == "/help":
        help_text = """
[bold]内置命令:[/bold]
  /model        列出所有可用模型
  /model <name> 切换到指定模型
  /clear        清除对话历史
  /help         显示此帮助
  /exit, /quit  退出程序
"""
        return True, help_text.strip()

    return False, ""


# ---- 输入获取 ----

def get_user_input(session) -> str:
    """获取用户输入，兼容 prompt_toolkit 和 input() 两种模式。

    session 为 None 表示降级模式（纯 input），否则为 PromptSession 实例。
    """
    if session is not None:
        try:
            return session.prompt().strip()
        except KeyboardInterrupt:
            console.print("\n[dim]（按 Ctrl+D 或输入 /exit 退出）[/dim]")
            return ""
        except EOFError:
            console.print("\n[bold yellow]再见！[/bold yellow]")
            sys.exit(0)
    else:
        try:
            return input("\n>>> ").strip()
        except KeyboardInterrupt:
            console.print("\n[dim]（按 Ctrl+C 再按一次，或输入 /exit 退出）[/dim]")
            return ""
        except EOFError:
            console.print("\n[bold yellow]再见！[/bold yellow]")
            sys.exit(0)


# ---- 程序入口 ----

def main():
    parser = argparse.ArgumentParser(description="LangChain 智能编程助手 (类 Claude Code)")
    parser.add_argument(
        "--model", "-m",
        default=Config.DEFAULT_MODEL,
        help=f"启动时使用的模型 (默认: {Config.DEFAULT_MODEL})",
    )
    args = parser.parse_args()

    # 启动界面
    console.print(Panel.fit(
        "[bold cyan]LangChain Claude Code[/bold cyan] — 智能编程助手\n\n"
        "基于 LangChain + tool-calling agent\n"
        "支持 DeepSeek / Qwen / OpenAI 多模型切换\n\n"
        "输入 [bold]/help[/bold] 查看帮助，[bold]/exit[/bold] 退出",
        border_style="cyan",
    ))

    # 初始化模型管理器和 Agent
    try:
        model_manager = ModelManager(default_model=args.model)
        agent = CodeAgent(model_manager)
        console.print(f"[dim]当前模型: {model_manager.display_name()}[/dim]")
    except Exception as e:
        console.print(f"[bold red]初始化失败: {e}[/bold red]")
        console.print("[dim]请检查 API 密钥配置（环境变量 DEEPSEEK_API_KEY / DASHSCOPE_API_KEY / OPENAI_API_KEY）[/dim]")
        return

    # 创建输入会话（自动降级）
    session = _create_pt_session()
    if session is None:
        console.print("[dim]（使用基础输入模式，Enter 提交，不支持多行编辑）[/dim]")

    # 主循环
    while True:
        user_input = get_user_input(session)
        if not user_input:
            continue

        # 检查内置命令
        handled, output = handle_builtin_command(user_input, agent)
        if handled:
            console.print(output)
            continue

        # 交给 Agent 处理
        console.print(f"[dim]处理中... ({agent.current_model_display})[/dim]")
        try:
            response = agent.invoke(user_input)
        except KeyboardInterrupt:
            console.print("[dim]已中断[/dim]")
            continue
        except Exception as e:
            console.print(f"[bold red]执行出错: {e}[/bold red]")
            continue

        # 渲染 Agent 回复（Markdown）
        console.print()
        try:
            md = Markdown(response, code_theme="monokai")
            console.print(md)
        except Exception:
            console.print(response)
        console.print()


if __name__ == "__main__":
    main()
