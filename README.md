# BenWeiClaude — 智能编程助手

基于 **LangChain 1.3 + tool-calling agent** 构建的 CLI 智能编程助手，类似 Claude Code，支持多模型热切换、对话记忆保留、Rich 渲染输出。

## 特性

- **多模型支持** — DeepSeek / 通义千问 (Qwen) / OpenAI 多提供商，运行时 `/model` 命令热切换，对话历史不丢失
- **8 个内置工具** — 文件读写编辑、Glob/Grep 搜索、Bash 命令执行、网页抓取与搜索
- **Rich 终端渲染** — Markdown 语法高亮、面板布局、美化输出
- **对话记忆** — 基于 LangGraph InMemorySaver，跨轮对话自动关联上下文
- **终端自适应** — Windows 控制台下自动使用 prompt_toolkit（支持 Alt+Enter 多行编辑），其他终端降级为 input()
- **安全设计** — Bash 命令执行前完整打印，可审查；API 密钥从环境变量读取，不硬编码

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API 密钥

```bash
# 至少配置一个
export DEEPSEEK_API_KEY="sk-xxxxxxxx"
export DASHSCOPE_API_KEY="sk-xxxxxxxx"   # 阿里云灵积（通义千问）
export OPENAI_API_KEY="sk-xxxxxxxx"
```

### 3. 启动

```bash
# 默认使用 DeepSeek
python main.py

# 指定启动模型
python main.py --model qwen
python main.py --model openai
```

### 4. 内置命令

| 命令 | 说明 |
|------|------|
| `/model` | 列出所有可用模型及其配置状态 |
| `/model <name>` | 切换到指定模型（deepseek / qwen / qwen-max / openai / openai-mini） |
| `/clear` | 清除对话历史，开始新对话 |
| `/help` | 显示帮助信息 |
| `/exit`, `/quit` | 退出程序 |

## 项目架构

```
benweiclaude/
├── main.py              # CLI 入口：参数解析、终端适配、主循环、Rich 渲染
├── agent.py             # Agent 核心：基于 LangChain create_agent + InMemorySaver
├── config.py            # 全局配置：API 密钥、Agent 参数、模型参数
├── model_manager.py     # 模型管理器：多提供商 LLM 创建与热切换
├── prompt.py            # 系统提示词：Agent 角色定义、工具使用规范
├── tools/
│   ├── __init__.py      # 工具注册与导出
│   ├── file_tools.py    # ReadFile / WriteFile / EditFile
│   ├── search_tools.py  # Glob（文件名搜索）/ Grep（内容正则搜索）
│   ├── bash_tool.py     # Shell 命令执行
│   └── web_tools.py     # WebFetch（网页抓取）/ WebSearch（DuckDuckGo 搜索）
└── requirements.txt
```

### 架构说明

- **Agent 层** (`agent.py`) — 使用 LangChain 1.3 的 `create_agent` 构建 LangGraph 架构的 agent 图。`InMemorySaver` 作为 checkpointer，通过 `thread_id` 区分会话，模型切换时重建 agent 图但复用 checkpointer，确保历史消息不丢失。
- **模型层** (`model_manager.py`) — 所有模型（DeepSeek、Qwen、OpenAI）均兼容 OpenAI API 格式，通过 `ChatOpenAI` 统一调用，仅 `base_url` 不同。`MODEL_REGISTRY` 字典作为注册表，添加新模型只需增加一条记录。
- **工具层** (`tools/`) — 8 个 LangChain `BaseTool` 子类，使用 Pydantic v2 定义参数 schema，工具与 agent 完全解耦。
- **入口层** (`main.py`) — 参数解析、Rich 控制台初始化、prompt_toolkit 会话创建、主循环（内置命令 vs Agent 调用分发）。

## 配置项

通过环境变量 `CC_DEFAULT_MODEL` 可设置默认启动模型，支持 `deepseek`（默认）、`qwen`、`qwen-max`、`openai`、`openai-mini`。

Agent 参数在 `config.py` 中调整：

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `MAX_ITERATIONS` | 30 | 单次最大工具调用轮数 |
| `TEMPERATURE` | 0.3 | 生成温度（偏低以保证代码质量） |
| `MAX_TOKENS` | 8192 | 单次回复最大 token 数 |
| `MAX_TOKEN_LIMIT` | 8000 | 记忆缓冲区最大 token 数 |

## 依赖

- **langchain >= 1.3.0** — Agent 框架
- **langchain-openai >= 1.3.0** — LLM 调用（兼容多提供商）
- **prompt_toolkit >= 3.0.0** — 终端输入增强
- **rich >= 13.0.0** — Markdown 终端渲染
- **tiktoken >= 0.13.0** — Token 计数

## License

MIT
