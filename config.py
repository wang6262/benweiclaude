"""
配置管理模块 —— 管理 API 密钥、默认模型、工作目录等全局配置。
所有敏感信息从环境变量读取，不硬编码。
"""

import os
from pathlib import Path


class Config:
    """全局配置单例，通过类属性访问所有配置项。"""

    # 工作目录 —— Agent 的文件操作默认在此目录下进行
    WORK_DIR: str = str(Path.cwd())

    # 默认启用的模型名称，对应 model_manager 中的注册 key
    DEFAULT_MODEL: str = os.getenv("CC_DEFAULT_MODEL", "deepseek")

    # ---- 模型 API 密钥（从环境变量读取）----
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DASHSCOPE_API_KEY: str = os.getenv("DASHSCOPE_API_KEY", "")  # 阿里云灵积（通义千问）
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")

    # ---- Agent 参数 ----
    MAX_ITERATIONS: int = 30  # Agent 单次最大工具调用轮数
    TEMPERATURE: float = 0.3  # 生成温度，偏低以保证代码质量
    MAX_TOKENS: int = 8192  # 单次回复最大 token 数

    # ---- 对话记忆 ----
    MAX_TOKEN_LIMIT: int = 8000  # 记忆缓冲区最大 token 数

    @classmethod
    def get_api_key(cls, model_name: str) -> str:
        """根据模型名称获取对应的 API 密钥。"""
        mapping = {
            "deepseek": cls.DEEPSEEK_API_KEY,
            "qwen": cls.DASHSCOPE_API_KEY,
            "openai": cls.OPENAI_API_KEY,
        }
        return mapping.get(model_name, "")

    @classmethod
    def check_model_available(cls, model_name: str) -> bool:
        """检查指定模型的 API 密钥是否已配置。"""
        return bool(cls.get_api_key(model_name))
