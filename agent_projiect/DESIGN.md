# Project Class Agent 设计文档

## 1. 项目概述

**项目名称**: project_class_agent
**项目类型**: Python CLI Agent
**核心功能**: 基于 ReAct 模式的 Agent Loop，支持多轮对话、工具调用、session 持久化
**目标用户**: 开发者，需要在指定项目目录中通过自然语言完成文件操作、代码任务

---

## 2. 架构设计

### 2.1 核心组件

```
┌─────────────────────────────────────────────────────────────┐
│                        CLI Layer                           │
│                   (交互式命令行入口)                         │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                     Agent Core                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │  Session    │  │   Agent     │  │   Tool Registry     │ │
│  │  Manager    │  │   Loop      │  │                     │ │
│  └─────────────┘  └─────────────┘  └─────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    Tool Layer                              │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐  │
│  │File Read │ │File Write│ │ ChangeDir│ │   Search     │  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────┘  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐  │
│  │Memory    │ │Memory    │ │Memory    │ │Memory        │  │
│  │Search    │ │Get       │ │Write     │ │List          │  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                      LLM API                               │
│              (MiniMax / OpenAI compatible)                 │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 目录结构

```
project_class_agent/
├── __init__.py
├── main.py              # CLI 入口
├── config.py            # 配置加载
├── agent/
│   ├── __init__.py
│   ├── core.py            # Agent Loop 核心逻辑
│   ├── session.py         # Session 管理
│   ├── memory_manager.py  # 长期记忆管理
│   └── types.py           # 类型定义
├── tools/
│   ├── __init__.py
│   ├── registry.py        # 工具注册表
│   ├── file_tools.py      # 文件读写工具
│   ├── dir_tools.py       # 目录操作工具
│   └── memory_tools.py    # 长期记忆工具
├── cli/
│   ├── __init__.py
│   ├── interactive.py     # 交互式 CLI
│   └── formatter.py       # 输出格式化
└── prompts/
    └── system_prompt.py   # 系统提示词
```

---

## 3. 功能规格

### 3.1 Agent Loop

**职责**: 维护消息历史，调用 LLM，执行工具，形成 ReAct 循环

**流程**:
```
User Input → Build Messages → Call LLM → Check Tool Calls
                                              │
                    ┌─────────────────────────┼─────────────────────────┐
                    │                         │                         │
               No Tool Call            Tool Call Found            Tool Call Found
                    │                         │                         │
              Return Answer           Execute Tool(s)             Retry/Error
                    │                         │                         │
                    └─────────────────────────┼─────────────────────────┘
                                              │
                                         Loop Back
```

**消息格式** (OpenAI Compatible):
```python
messages = [
    {"role": "system", "content": "You are a helpful agent..."},
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "...", "tool_calls": [...]},
    {"role": "tool", "tool_call_id": "...", "content": "..."},
]
```

### 3.2 Session 管理

**职责**: 持久化会话状态，支持多轮对话恢复

**Session 数据结构**:
```python
@dataclass
class Session:
    session_id: str          # UUID
    created_at: int          # Unix timestamp
    updated_at: int          # Unix timestamp
    project_path: str        # 工作目录
    messages: list           # 消息历史
    context: dict            # 额外上下文
```

**Session 存储**:
- 位置: `{project_path}/.agent_sessions/`
- 格式: JSON 文件，每 session 一文件
- 命名: `{session_id}.json`

**Session 生命周期**:
| 操作 | 说明 |
|------|------|
| create | 新建 session，生成 UUID |
| save | 每次交互后自动保存 |
| load | 根据 session_id 恢复会话 |
| list | 列出所有 session |
| delete | 删除指定 session |

### 3.3 工具集

#### 3.3.1 文件工具 (File Tools)

| 工具名 | 参数 | 返回 | 说明 |
|--------|------|------|------|
| read_file | path: str, lines: int=100 | str | 读取文件内容 |
| write_file | path: str, content: str | bool | 写入文件内容 |
| edit_file | path: str, old: str, new: str | bool | 替换文件中特定内容 |
| list_dir | path: str | list | 列出目录内容 |

#### 3.3.2 目录工具 (Dir Tools)

| 工具名 | 参数 | 返回 | 说明 |
|--------|------|------|------|
| change_directory | path: str | str | 切换工作目录 |
| getcwd | - | str | 获取当前目录 |
| mkdir | path: str | bool | 创建目录 |
| rmdir | path: str | bool | 删除空目录 |

#### 3.3.3 搜索工具 (Search Tools)

| 工具名 | 参数 | 返回 | 说明 |
|--------|------|------|------|
| search_files | pattern: str, path: str | list | 按模式搜索文件 |
| grep | pattern: str, path: str | list | 文件内容搜索 |

#### 3.3.4 长期记忆工具 (Memory Tools)

| 工具名 | 参数 | 返回 | 说明 |
|--------|------|------|------|
| memory_search | query: str, max_results: int=5 | list | 关键词搜索记忆文件 |
| memory_get | file_path: str | dict | 读取指定记忆文件完整内容 |
| memory_write | file_path: str, content: str, mode: str="append" | dict | 写入/追加记忆内容 |
| memory_list | - | dict | 列出所有记忆文件 |

**记忆存储结构**:
```
{project_path}/.agent_memory/
├── MEMORY.md              # 长期记忆主文件
└── memory/                # 细分记忆（按主题或日期）
    ├── user-preferences.md
    ├── decisions.md
    └── 2026-05-19.md
```

**设计原则**:
- 纯 Markdown 存储，人类可直接阅读和编辑
- 按项目隔离（每个项目独立 `.agent_memory/`）
- Agent 自主决定何时读写记忆
- 写入时自动附加时间戳（`[YYYY-MM-DD HH:MM]`）
- 搜索采用关键词匹配（预留向量语义搜索扩展接口）

### 3.3.5 Skill 系统

**职责**: 通过 Markdown 配置扩展 Agent 能力，支持斜杠命令触发和关键词自动触发

**Skill 来源**（按优先级加载）:
1. 内置 Skills（`skills/builtin/` 目录下的 Python 类）
2. 项目级 Skills（`{project_path}/.claude/commands/` 目录下的 `.md` 文件）
3. 用户自定义 Skills（通过 `config.yaml` 中的 `skill_dirs` 配置）

**Skill 文件格式**:
```markdown
---
name: skill-name
description: Short description
trigger_keywords: keyword1, keyword2
skip_keywords: skip1, skip2
tools: read_file, write_file
parameters:
  param1: description of param1
---

# Prompt Template

Your prompt content here with {{user_input}} placeholders.
```

**触发方式**:
| 方式 | 说明 | 示例 |
|------|------|------|
| 斜杠命令 | 用户主动输入 `/skill-name args` | `/explain agent/core.py` |
| 自动触发 | 用户输入包含 `trigger_keywords` 时自动激活 | 输入包含 "explain" 自动触发 explain skill |

**Skill 生命周期**:
1. 解析用户输入，检查是否为斜杠命令或匹配自动触发关键词
2. 构建 Skill Prompt（模板变量替换）
3. 将 Skill Prompt 注入 System Prompt 的 `## Active Skill Context` 区块
4. 执行正常 Agent Loop
5. Skill 结束后清除上下文

### 3.4 CLI 交互

**命令格式**:
```
$ agent-cli [options]

Options:
  --session SESSION_ID    指定 session ID（省略则创建新 session）
  --project PATH         指定工作目录（默认当前目录）
  --model MODEL_NAME     指定模型
  --list-sessions        列出所有 session
  --delete-session ID   删除指定 session
  --help                 显示帮助
```

**交互模式**:
```
> read_file(path="README.md")
Tool: read_file
Result: 文件内容...

> 请帮我添加一个新功能
Agent: 我来帮你添加...
(自动执行相应工具)
```

**退出命令**:
- `exit` / `quit` / `q` - 退出并保存 session
- `\clear` - 清屏
- `\sessions` - 列出所有 session
- `\switch SESSION_ID` - 切换 session
- `\skills` - 列出所有可用 skills
- `\memories` - 列出长期记忆文件

### 3.5 配置

**配置文件**: `config.yaml` 或 `config.json`

```yaml
project_class: /path/to/project   # 工作目录（必须）
llm:
  provider: minimax              # 或 openai
  api_key: xxx                   # API Key
  model: MiniMax-M2.5-highspeed  # 模型名称
  base_url: https://api.minimaxi.com/v1
  temperature: 0.7
  max_tokens: 4096

agent:
  max_iterations: 20             # 最大迭代次数
  tool_timeout: 60               # 工具超时（秒）
  session_dir: .agent_sessions   # session 存储目录

tools:
  enabled:                       # 启用的工具列表
    - read_file
    - write_file
    - edit_file
    - list_dir
    - change_directory
    - getcwd
    - mkdir
    - search_files
    - grep
```

**配置加载优先级**:
1. 命令行参数（最高优先）
2. 环境变量
3. 配置文件 `config.yaml` / `config.json`
4. 默认值

---

## 4. 数据流

### 4.1 单次请求流程

```
┌──────────┐    ┌───────────┐    ┌───────────┐    ┌──────────┐
│  User   │───▶│   CLI     │───▶│ Agent Loop│───▶│  Tools   │
│  Input  │    │           │    │           │    │          │
└──────────┘    └───────────┘    └───────────┘    └──────────┘
                                     │                  │
                                     ▼                  ▼
                              ┌───────────┐      ┌──────────┐
                              │  Session  │      │   LLM    │
                              │  Manager  │      │   API    │
                              └───────────┘      └──────────┘
                                     │                  │
                                     ▼                  ▼
                              ┌───────────┐      ┌──────────┐
                              │  Storage  │◀────│ Response │
                              │  (JSON)   │      │          │
                              └───────────┘      └──────────┘
```

### 4.2 Session 持久化

```
启动 CLI
    │
    ▼
加载/创建 Session
    │
    ▼
读取 Session 历史消息 ──▶ 构建 LLM 请求
    │
    ▼
保存 Session ───────────▶ 更新 messages + updated_at
    │
    ▼
CLI 循环
```

---

## 5. 类/模块设计

### 5.1 Agent Core

```python
class Agent:
    def __init__(self, config: AgentConfig, session: Session, tools: ToolRegistry, skills: SkillRegistry)
    def run(self, user_input: str) -> str  # 同步单轮
    def _build_messages(self) -> list
    def _call_llm(self, messages: list) -> LLMResponse
    def _execute_tool(self, tool_call: ToolCall) -> Any
    def _should_continue(self, iteration: int) -> bool
    memory_manager: MemoryManager  # 长期记忆管理器实例
```

### 5.2 Session Manager

```python
class SessionManager:
    def __init__(self, session_dir: Path)
    def create_session(self, project_path: str) -> Session
    def load_session(self, session_id: str) -> Session | None
    def save_session(self, session: Session) -> None
    def list_sessions(self) -> list[Session]
    def delete_session(self, session_id: str) -> bool
    def get_or_create_session(self, session_id: str | None, project_path: str) -> Session
```

### 5.3 Tool Registry

```python
class ToolRegistry:
    def __init__(self)
    def register(self, tool: Tool) -> None
    def get_tool(self, name: str) -> Tool | None
    def list_tools(self) -> list[str]
    def get_schemas(self) -> list[dict]  # 返回 LLM 工具 schema
    def execute(self, name: str, **kwargs) -> Any
```

### 5.4 Tool 接口

```python
from abc import ABC, abstractmethod

class Tool(ABC):
    name: str
    description: str
    parameters: dict  # JSON Schema

    @abstractmethod
    def execute(self, **kwargs) -> Any:
        pass
```

### 5.5 Skill 系统

```python
class Skill(ABC):
    name: str                          # Skill 名称（斜杠命令名）
    description: str                   # 描述
    trigger_keywords: list[str]        # 自动触发关键词
    skip_keywords: list[str]           # 跳过关键词
    required_tools: list[str]          # 依赖的工具
    def build_prompt(self, user_input: str, **kwargs) -> str  # 构建注入提示词
    def should_trigger(self, user_input: str) -> bool         # 检查是否自动触发
    def parse_args(self, args_str: str) -> dict[str, Any]     # 解析斜杠命令参数

class MarkdownSkill(Skill):
    # 基于 Markdown 配置文件的 Skill 实现
    def __init__(self, config: MarkdownSkillConfig)

class SkillRegistry:
    def __init__(self)
    def register(self, skill: Skill) -> None
    def get_skill(self, name: str) -> Skill | None
    def list_skills(self) -> list[Skill]
    def find_skill_by_command(self, user_input: str) -> tuple[Skill, str] | None
    def find_skill_by_trigger(self, user_input: str) -> Skill | None

class SkillLoader:
    def __init__(self, *dirs: str)
    def load_all(self) -> list[Skill]        # 从所有目录加载 Skill
    def load_file(self, file_path: Path) -> Skill | None    # 从 .md 文件加载
    def load_folder(self, folder_path: Path) -> Skill | None # 从文件夹加载
```

### 5.6 Memory Manager

```python
class MemoryManager:
    def __init__(self, project_path: str)
    def get(self, file_path: str) -> dict              # 读取记忆文件
    def write(self, file_path: str, content: str, mode: str) -> dict  # 写入记忆
    def search(self, query: str, max_results: int) -> dict            # 关键词搜索
    def list_files(self) -> dict                                      # 列出记忆文件
```

---

## 6. 错误处理

| 错误类型 | 处理方式 | 重试策略 |
|----------|----------|----------|
| LLM API 超时 | 返回错误信息 | 最多 3 次 |
| LLM API 错误 | 记录日志，返回错误 | 不重试 |
| 工具执行失败 | 返回错误信息 | 不重试 |
| Session 加载失败 | 创建新 Session | N/A |
| 配置文件缺失 | 使用默认配置 | N/A |

---

## 7. 参考 openclaw 实现的关键点

### 7.1 Session ID 格式
使用 UUID v4 格式，与 openclaw 保持一致

### 7.2 Session 存储结构
参考 `src/sessions/session-id-resolution.ts` 的匹配逻辑，但简化为单文件存储

### 7.3 消息历史维护
参考 openclaw 的 transcript 机制，维护完整的对话历史用于上下文

### 7.4 Send Policy（可选扩展）
预留 `send_policy` 字段用于未来过滤规则

---

## 8. 依赖

```txt
langchain-openai>=0.1.0
pyyaml>=6.0
python-dotenv>=1.0.0
pydantic>=2.0
```

---

## 9. 待定项

- [x] 长期记忆系统（Markdown 文件存储 + 关键词搜索）
- [ ] 语义记忆搜索（向量嵌入 + 向量数据库）
- [ ] 工具执行 Approval 机制（类似 openclaw 的 exec-approval）
- [ ] 异步流式输出支持
- [ ] 多模型支持切换
- [ ] MCP (Model Context Protocol) 工具扩展
