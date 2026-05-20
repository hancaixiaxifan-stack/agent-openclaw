# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Python CLI Agent built with the **ReAct pattern** (Reasoning + Acting). It uses LangChain's OpenAI-compatible interface to call the **MiniMax API** (base model: `MiniMax-M2.5-highspeed`). The agent supports multi-turn conversations with tool calling, session persistence, a Markdown-based Skill system, and semantic long-term memory via ChromaDB + Ollama.

## Common Commands

```bash
# Run the agent interactively (uses current directory as project)
python main.py

# Run with a specific project directory
python main.py --project D:\your\project\path

# Resume a previous session
python main.py --session <session-id-prefix>

# List all sessions
python main.py --list-sessions

# Install dependencies
pip install -r requirements.txt
```

There are **no tests** in this codebase yet. No build step is required.

## High-Level Architecture

### ReAct Loop (`agent/core.py`)

The `Agent.run()` method implements the core loop:

1. **Skill Check** — Parses user input for slash commands (`/skill-name args`) or auto-triggers based on keywords
2. **Message Building** — Combines system prompt + session history + optional skill prompt injection
3. **LLM Call** — Uses `langchain_openai.ChatOpenAI` with `tool_choice="auto"`
4. **Tool Execution** — If the LLM returns `tool_calls`, executes them via `ToolRegistry` and feeds results back as `role: tool` messages
5. **Loop** — Continues until no tool calls remain or `max_iterations` (default 20) is reached

**Important**: `create_agent()` in `agent/core.py` registers tools in two phases: base tools first, then memory tools after `Agent` instantiation (because memory tools need `agent.memory_manager`).

### Tool System (`tools/`)

Tools are simple ABC classes with `name`, `description`, `parameters` (JSON Schema), and `execute()`. The `ToolRegistry` converts them to OpenAI-compatible function schemas for the LLM.

**Current tools**:
- File ops: `read_file`, `write_file`, `edit_file`, `list_dir`
- Directory ops: `change_directory`, `getcwd`, `mkdir`, `rmdir`
- Search: `search_files`, `grep`
- Memory: `memory_search`, `memory_get`, `memory_write`, `memory_list`

### Skill System (`skills/`)

Skills extend the agent via **Markdown configuration files** with YAML frontmatter. They are loaded from three sources (in priority order):

1. `skills/builtin/` — Python classes
2. `{project_path}/.claude/commands/` — `.md` files
3. User-defined dirs from `config.yaml`

**Skill activation**:
- **Slash command**: `/explain agent/core.py`
- **Auto-trigger**: User input contains a `trigger_keyword`

When active, the skill's prompt template is injected into the system prompt under `## Active Skill Context`. The skill context is cleared after the turn completes.

### Session Management (`agent/session.py`)

Sessions are stored as JSON files in `{project_path}/.agent_sessions/{uuid}.json`. Each session contains the full message history (OpenAI format) plus a `context` dict. Sessions auto-save after every interaction.

### Long-Term Memory (`agent/memory_manager.py`)

**Dual storage**:
- **Markdown files** (`{project_path}/.agent_memory/`) — human-readable source of truth
- **ChromaDB index** (`{project_path}/.agent_chroma/`) — vector index for semantic search

`memory_write()` appends content to Markdown with a timestamp header, then indexes the new content into ChromaDB.

`memory_search()` tries **vector search first** (calls Ollama's `/api/embeddings` endpoint with `qwen3-embedding:0.6b`), falling back to keyword search if ChromaDB or Ollama is unavailable.

**Ollama configuration** (via environment variables):
- `OLLAMA_URL` — default `http://localhost:11434/api/embeddings`
- `OLLAMA_MODEL` — default `qwen3-embedding:0.6b`

## Key Design Decisions

- **LLM Provider**: MiniMax via OpenAI-compatible API (`base_url: https://api.minimaxi.com/v1`). The API key comes from `.env` (`MINIMAXI_API_KEY`).
- **No async**: The entire agent loop is synchronous. No streaming support.
- **No README**: This project has no README.md; DESIGN.md is the authoritative documentation.
- **State persistence**: Only sessions are persisted (JSON). Agent configuration is ephemeral per run.
- **Memory ownership**: Memories are scoped per `project_path`. Each project has its own `.agent_memory/` and `.agent_chroma/`.
