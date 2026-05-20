"""Long-term memory tools for the agent."""
from typing import Any

from tools.registry import Tool
from agent.memory_manager import MemoryManager


class MemorySearchTool(Tool):
    """Search long-term memory by keywords."""

    def __init__(self, memory_manager: MemoryManager):
        self._memory = memory_manager

    @property
    def name(self) -> str:
        return "memory_search"

    @property
    def description(self) -> str:
        return (
            "Search long-term memory files (MEMORY.md and memory/*.md) for relevant information. "
            "Use this BEFORE answering questions about prior work, decisions, preferences, people, "
            "or any context that might have been remembered from past sessions. "
            "Returns matching snippets with file paths and line numbers."
        )

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query (keywords or natural language)"
                },
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results to return (default: 5)",
                    "default": 5
                }
            },
            "required": ["query"]
        }

    def execute(self, query: str, max_results: int = 5, **kwargs) -> Any:
        return self._memory.search(query, max_results=max_results)


class MemoryGetTool(Tool):
    """Read a specific memory file."""

    def __init__(self, memory_manager: MemoryManager):
        self._memory = memory_manager

    @property
    def name(self) -> str:
        return "memory_get"

    @property
    def description(self) -> str:
        return (
            "Read the full contents of a specific memory file. "
            "Use this after memory_search to retrieve the complete context of a relevant memory. "
            "Common files: 'MEMORY.md' (main long-term memory), 'memory/YYYY-MM-DD.md' (dated notes)."
        )

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Path to the memory file, relative to .agent_memory/ (e.g., 'MEMORY.md', 'memory/preferences.md')"
                }
            },
            "required": ["file_path"]
        }

    def execute(self, file_path: str, **kwargs) -> Any:
        return self._memory.get(file_path)


class MemoryWriteTool(Tool):
    """Write or update a memory file."""

    def __init__(self, memory_manager: MemoryManager):
        self._memory = memory_manager

    @property
    def name(self) -> str:
        return "memory_write"

    @property
    def description(self) -> str:
        return (
            "Write content to a long-term memory file. "
            "The agent should use this autonomously when it learns something worth remembering: "
            "user preferences, important decisions, project conventions, key facts, TODOs, etc. "
            "mode='append' adds with timestamp (default). mode='overwrite' replaces the entire file. "
            "mode='prepend' adds to the top."
        )

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "Target memory file path, relative to .agent_memory/ (e.g., 'MEMORY.md', 'memory/decisions.md')"
                },
                "content": {
                    "type": "string",
                    "description": "Content to write. Use Markdown format. Be concise and factual."
                },
                "mode": {
                    "type": "string",
                    "description": "Write mode: 'append' (default, adds with timestamp), 'overwrite' (replace file), 'prepend' (add to top)",
                    "enum": ["append", "overwrite", "prepend"],
                    "default": "append"
                }
            },
            "required": ["file_path", "content"]
        }

    def execute(self, file_path: str, content: str, mode: str = "append", **kwargs) -> Any:
        return self._memory.write(file_path, content, mode=mode)


class MemoryListTool(Tool):
    """List all memory files."""

    def __init__(self, memory_manager: MemoryManager):
        self._memory = memory_manager

    @property
    def name(self) -> str:
        return "memory_list"

    @property
    def description(self) -> str:
        return "List all existing long-term memory files for this project."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {}
        }

    def execute(self, **kwargs) -> Any:
        return self._memory.list_files()


def get_memory_tools(memory_manager: MemoryManager) -> list[Tool]:
    """Get all memory tools bound to a MemoryManager instance."""
    return [
        MemorySearchTool(memory_manager),
        MemoryGetTool(memory_manager),
        MemoryWriteTool(memory_manager),
        MemoryListTool(memory_manager),
    ]
