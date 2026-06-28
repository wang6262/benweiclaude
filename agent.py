"""
Agent 核心 —— 基于 LangChain 1.3 的 create_agent（langgraph 架构）。
支持动态切换模型（保留对话记忆），封装 agent 图创建和调用。
"""

from langchain.agents import create_agent
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.checkpoint.memory import InMemorySaver

from config import Config
from model_manager import ModelManager
from prompt import SYSTEM_PROMPT
from tools import get_all_tools


class CodeAgent:
    """
    智能编程助手 Agent。

    基于 LangChain 1.3 的 create_agent（langgraph 架构）：
    - 使用 InMemorySaver 管理对话记忆（自动保存/恢复 messages）
    - 模型切换时重建 agent 图，但 checkpointer 和 thread_id 不变，保留对话历史
    - system_prompt 在 create_agent 时注入，后续调用无需重复传入

    Attributes:
        model_manager: 模型管理器，持有当前 LLM
        tools: 工具列表
        checkpointer: InMemorySaver 实例（对话状态持久化）
        thread_id: 对话线程 ID（用于 checkpointer 区分不同会话）
        agent_graph: 编译后的 agent 图（每次模型切换时重建）
    """

    def __init__(self, model_manager: ModelManager):
        self.model_manager = model_manager
        self.tools = get_all_tools()
        # InMemorySaver: 内存中的对话状态持久化器（跨 invoke 保留消息历史）
        self.checkpointer = InMemorySaver()
        # thread_id: 区分不同对话会话的标识符
        self.thread_id = "default"
        # 构建 agent 图
        self.agent_graph = self._build_agent_graph()

    def _build_agent_graph(self):
        """根据当前 LLM 构建 agent 图。

        每次模型切换时调用此方法重建图结构，
        但复用 checkpointer 和 thread_id，确保对话历史不丢失。
        """
        return create_agent(
            model=self.model_manager.llm,
            tools=self.tools,
            system_prompt=SYSTEM_PROMPT,  # LangChain 1.3 直接接受 str，自动转为 SystemMessage
            checkpointer=self.checkpointer,
        )

    def switch_model(self, model_name: str) -> str:
        """切换到指定模型，重建 agent 图，保留对话记忆。

        Args:
            model_name: 目标模型名称（如 "qwen"、"openai"）

        Returns:
            切换结果的描述字符串
        """
        old_name = self.model_manager.current
        try:
            self.model_manager.switch(model_name)
        except ValueError as e:
            return str(e)

        # 重建 agent 图（新模型，但 checkpointer 和 thread_id 不变）
        self.agent_graph = self._build_agent_graph()

        from model_manager import MODEL_REGISTRY
        old_display = MODEL_REGISTRY[old_name]["name"]
        new_display = MODEL_REGISTRY[model_name]["name"]
        return f"已从 {old_display} 切换到 {new_display}"

    def invoke(self, user_input: str) -> str:
        """调用 Agent 处理用户输入。

        每次调用只传入最新用户消息（HumanMessage），
        历史消息由 checkpointer 自动管理和拼接。

        Args:
            user_input: 用户消息文本

        Returns:
            Agent 的最终回复文本
        """
        try:
            # invoke 的 config 中指定 thread_id，让 checkpointer 知道这是哪个会话
            config = {"configurable": {"thread_id": self.thread_id}}
            result = self.agent_graph.invoke(
                {"messages": [HumanMessage(content=user_input)]},
                config=config,
            )
            # 提取最终回复 —— messages 列表中最后一条 AIMessage 的非空 content
            messages = result.get("messages", [])
            for msg in reversed(messages):
                if isinstance(msg, AIMessage) and msg.content:
                    return msg.content
            return "Agent 未返回有效回复。"
        except Exception as e:
            return f"Agent 执行出错: {e}"

    def clear_memory(self):
        """清除对话记忆，开始新对话。

        通过换一个新的 thread_id 实现（旧对话不会被删除，只是不再使用）。
        checkpointer 依然保留，但新 thread 下无历史消息。
        """
        import uuid
        self.thread_id = uuid.uuid4().hex[:12]

    @property
    def current_model_display(self) -> str:
        """当前模型的显示名称。"""
        return self.model_manager.display_name()
