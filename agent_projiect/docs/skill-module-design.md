# Skill 模块设计文档

## 概述

Skill 是比 Tool 更高层的抽象，可以组合多个 Tool 和提示词来完成复杂任务。本模块参考 Claude Code 的 Skill 设计模式，支持 Markdown 配置文件和斜杠命令触发。

## 核心概念

| 概念 | 说明 |
|------|------|
| **Tool** | 原子操作（读文件、执行命令），纯执行，无智能 |
| **Skill** | 组合体（提示词 + 多个工具 + 策略），包含领域知识 |

## 目录结构

```
agent_projiect/
├── skills/                   # Skill 模块
│   ├── __init__.py          # 模块入口
│   ├── base.py              # Skill 抽象基类 + MarkdownSkill
│   ├── registry.py          # Skill 注册表
│   ├── loader.py            # Markdown 配置加载器
│   └── builtin/             # 内置 Skill
│       └── __init__.py
├── .claude/                  # 用户自定义 Skill 配置目录
│   └── commands/
│       ├── code-review.md   # 示例：代码审查
│       └── explain.md       # 示例：代码解释
```

## 核心类设计

### 1. Skill 抽象基类

```python
class Skill(ABC):
    @property
    def name(self) -> str: ...           # Skill 名称（用于斜杠命令）
    @property
    def description(self) -> str: ...    # 描述
    @property
    def trigger_keywords(self) -> list[str]: ...  # 自动触发关键词
    @property
    def skip_keywords(self) -> list[str]: ...     # 跳过关键词
    def build_prompt(self, user_input: str, **kwargs) -> str: ...  # 构建提示词
    def should_trigger(self, user_input: str) -> bool: ...         # 是否自动触发
    def parse_args(self, args_str: str) -> dict: ...               # 解析参数
```

### 2. MarkdownSkill

从 Markdown 文件加载的 Skill 实现，支持 frontmatter 配置和模板变量替换。

### 3. SkillRegistry

```python
class SkillRegistry:
    def register(self, skill: Skill): ...
    def get_skill(self, name: str) -> Skill | None: ...
    def list_skills(self) -> list[Skill]: ...
    def find_skill_by_command(self, user_input: str) -> tuple[Skill, str] | None: ...
    def find_skill_by_trigger(self, user_input: str) -> Skill | None: ...
```

### 4. SkillLoader

从 `.claude/commands/` 目录加载 Markdown 配置文件。

## Skill 配置格式

### Markdown 文件格式

```markdown
---
name: code-review
description: Review code for quality and security
trigger_keywords: review, 审查, 检查代码
skip_keywords: skip review
tools: read_file, grep
parameters:
  path: File path to review
  focus: Review focus area
---

You are a code reviewer. Review: {{user_input}}

## Instructions

1. Read the relevant files at {{path}}
2. Analyze for issues
3. Provide feedback

## Output Format

### Summary
[Overall assessment]

### Issues
- [Issue 1]
- [Issue 2]
```

### Frontmatter 字段

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `name` | string | 否 | Skill 名称，默认使用文件名 |
| `description` | string | 否 | Skill 描述 |
| `trigger_keywords` | string | 否 | 自动触发关键词（逗号分隔） |
| `skip_keywords` | string | 否 | 跳过触发的关键词 |
| `tools` | string | 否 | 依赖的工具列表（逗号分隔） |
| `parameters` | dict | 否 | 参数定义 |

### 模板变量

- `{{user_input}}` - 原始用户输入
- `{{param_name}}` - 从前端传入的参数

## 使用方式

### 1. 添加新 Skill

在 `.claude/commands/` 目录下创建 Markdown 文件：

```bash
# 文件名就是 Skill 名称
touch .claude/commands/my-skill.md
```

### 2. 调用 Skill

**斜杠命令方式：**
```
/code-review agent/core.py
```

**自然语言方式：**
```
帮我用 code-review 检查这个文件
```

**自动触发：**
```
帮我审查一下代码  # 包含触发关键词"审查"，自动触发 code-review
```

### 3. 查看可用 Skill

```
\sessions  # 查看所有会话
\skills    # 查看所有可用 Skill
```

## Agent Loop 集成

### 执行流程

```python
def run(self, user_input: str) -> str:
    # 1. 检查斜杠命令
    skill = self._try_parse_skill_command(user_input)
    if skill:
        return self._run_with_skill(user_input, skill)

    # 2. 尝试自动触发
    skill = self._try_auto_trigger(user_input)
    if skill:
        return self._run_with_skill(user_input, skill)

    # 3. 普通模式
    return self._run_normal(user_input)
```

### 提示词注入

```python
def _build_messages(self) -> list[dict]:
    system_prompt = get_system_prompt(self.config.project_path)
    skill_prompt = self.session.context.get("skill_prompt")
    if skill_prompt:
        system_prompt += f"\n\n## Active Skill Context\n\n{skill_prompt}"
    # ...
```

## 示例 Skill

### 代码审查 Skill

```markdown
---
name: code-review
description: Review code for quality, security, and best practices
trigger_keywords: review, code review, 审查, 代码审查
tools: read_file, grep, search_files
---

You are an expert code reviewer. Review the code and provide actionable feedback.

## Instructions

1. First, understand what the user wants to review: {{user_input}}
2. Read the file(s) to understand the code
3. Analyze for:
   - Code quality issues
   - Security vulnerabilities
   - Performance problems
   - Best practice violations
4. Provide specific, actionable feedback with line references
```

### 代码解释 Skill

```markdown
---
name: explain
description: Explain code, concepts, or project structure
trigger_keywords: explain, what is, 理解, 解释
---

You are a technical explainer. Help the user understand: {{user_input}}

## Instructions

1. First, understand what the user wants explained
2. If it's about code, read the relevant files
3. Provide a clear, structured explanation
4. Use examples when helpful
5. Break down complex concepts into simpler parts
```

## 实现步骤

1. 创建 `skills/` 目录和基础文件（base.py, registry.py, loader.py）
2. 创建 `skills/builtin/__init__.py`（内置 Skill）
3. 修改 `agent/types.py` 添加 SkillInvocation
4. 修改 `agent/core.py` 集成 Skill 系统
5. 修改 `cli/interactive.py` 添加斜杠命令支持
6. 修改 `cli/formatter.py` 添加 format_skill_list
7. 创建示例 Skill 配置文件（.claude/commands/*.md）

## 验证方式

1. 启动 agent，输入 `\skills` 查看可用 Skill 列表
2. 输入 `/code-review test.py` 测试斜杠命令触发
3. 输入包含触发关键词的普通消息，测试自动触发
4. 验证 Skill 提示词正确注入到对话上下文
