"""
模型管理器 —— 统一管理 DeepSeek、Qwen（通义千问）、OpenAI 等多个模型提供商。
所有模型均兼容 OpenAI API 格式，通过 ChatOpenAI 统一调用，仅 base_url 不同。

支持运行时热切换模型（/model 命令），切换时保留对话历史。
"""

from langchain_openai import ChatOpenAI

from config import Config


# 模型注册表：每个模型定义 name（显示名）、base_url、model_id、api_key_env
MODEL_REGISTRY = {
    "deepseek": {
        "name": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "model_id": "deepseek-chat",
        "api_key_env": "DEEPSEEK_API_KEY",
    },
    "qwen": {
        "name": "Qwen (通义千问)",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model_id": "qwen-plus",
        "api_key_env": "DASHSCOPE_API_KEY",
    },
    "qwen-max": {
        "name": "Qwen Max (通义千问 Max)",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model_id": "qwen-max",
        "api_key_env": "DASHSCOPE_API_KEY",
    },
    "openai": {
        "name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "model_id": "gpt-4o",
        "api_key_env": "OPENAI_API_KEY",
    },
    "openai-mini": {
        "name": "OpenAI (GPT-4o Mini)",
        "base_url": "https://api.openai.com/v1",
        "model_id": "gpt-4o-mini",
        "api_key_env": "OPENAI_API_KEY",
    },
}


class ModelManager:
    """
    管理 LLM 实例的创建与切换。

    Attributes:
        current: 当前使用的模型名称（对应 MODEL_REGISTRY 的 key）
        _llm: 当前 ChatOpenAI 实例（懒加载）
    """

    def __init__(self, default_model: str | None = None):
        self.current = default_model or Config.DEFAULT_MODEL
        self._llm: ChatOpenAI | None = None

    def _build_llm(self, model_name: str) -> ChatOpenAI:
        """根据模型名称构建 ChatOpenAI 实例。

        Args:
            model_name: 模型注册表中的 key，如 "deepseek"、"qwen"

        Returns:
            配置好的 ChatOpenAI 实例

        Raises:
            ValueError: 模型名称未注册，或 API 密钥未配置
        """
        if model_name not in MODEL_REGISTRY:
            available = ", ".join(MODEL_REGISTRY.keys())
            raise ValueError(f"未知模型 '{model_name}'，可用模型: {available}")

        info = MODEL_REGISTRY[model_name]
        api_key = Config.get_api_key(model_name)

        if not api_key:
            raise ValueError(
                f"模型 '{model_name}' 的 API 密钥未配置。"
                f"请设置环境变量 {info['api_key_env']}"
            )

        return ChatOpenAI(
            model=info["model_id"],
            base_url=info["base_url"],
            api_key=api_key,
            temperature=Config.TEMPERATURE,
            max_tokens=Config.MAX_TOKENS,
        )

    @property
    def llm(self) -> ChatOpenAI:
        """获取当前 LLM 实例（懒加载，首次访问时创建）。"""
        if self._llm is None:
            self._llm = self._build_llm(self.current)
        return self._llm

    def switch(self, model_name: str) -> ChatOpenAI:
        """切换到指定模型并返回新的 LLM 实例。

        Args:
            model_name: 目标模型名称

        Returns:
            新的 ChatOpenAI 实例
        """
        old_name = self.current
        self._llm = self._build_llm(model_name)
        self.current = model_name
        old_display = MODEL_REGISTRY[old_name]["name"]
        new_display = MODEL_REGISTRY[model_name]["name"]
        print(f"\n[模型切换] {old_display} → {new_display}\n")
        return self._llm

    def list_models(self) -> list[dict]:
        """返回所有可用模型的信息列表，标记 API 密钥是否已配置。

        Returns:
            列表，每项包含 key, name, model_id, available 字段
        """
        result = []
        for key, info in MODEL_REGISTRY.items():
            result.append({
                "key": key,
                "name": info["name"],
                "model_id": info["model_id"],
                "available": Config.check_model_available(key),
            })
        return result

    def display_name(self) -> str:
        """获取当前模型的显示名称。"""
        return MODEL_REGISTRY.get(self.current, {}).get("name", self.current)
