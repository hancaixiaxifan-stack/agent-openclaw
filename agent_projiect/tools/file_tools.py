"""File operation tools."""
import os
from pathlib import Path
from typing import Any

from tools.registry import Tool


class ReadFileTool(Tool):
    """Tool for reading file contents."""

    @property
    def name(self) -> str:
        return "read_file"

    @property
    def description(self) -> str:
        return "Read the contents of a file. Use this to view file contents."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to the file to read"
                },
                "lines": {
                    "type": "integer",
                    "description": "Maximum number of lines to read (default: all)"
                }
            },
            "required": ["path"]
        }

    def execute(self, path: str, lines: int | None = None, **kwargs) -> Any:
        file_path = Path(path)
        if not file_path.exists():
            return {"error": f"File not found: {path}"}
        if not file_path.is_file():
            return {"error": f"Not a file: {path}"}
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                if lines:
                    content = "".join(f.readlines()[:lines])
                else:
                    content = f.read()
            return content
        except Exception as e:
            return {"error": f"Failed to read file: {str(e)}"}


class WriteFileTool(Tool):
    """Tool for writing file contents."""

    @property
    def name(self) -> str:
        return "write_file"

    @property
    def description(self) -> str:
        return "Write content to a file. Creates new file or overwrites existing."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to the file to write"
                },
                "content": {
                    "type": "string",
                    "description": "Content to write to the file"
                }
            },
            "required": ["path", "content"]
        }

    def execute(self, path: str, content: str, **kwargs) -> Any:
        file_path = Path(path)
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            return {"success": True, "path": str(file_path.absolute())}
        except Exception as e:
            return {"error": f"Failed to write file: {str(e)}"}


class EditFileTool(Tool):
    """Tool for editing specific content in a file."""

    @property
    def name(self) -> str:
        return "edit_file"

    @property
    def description(self) -> str:
        return "Edit a file by replacing specific text. Use for making targeted changes."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to the file to edit"
                },
                "old": {
                    "type": "string",
                    "description": "Text to find and replace"
                },
                "new": {
                    "type": "string",
                    "description": "Replacement text"
                }
            },
            "required": ["path", "old", "new"]
        }

    def execute(self, path: str, old: str, new: str, **kwargs) -> Any:
        file_path = Path(path)
        if not file_path.exists():
            return {"error": f"File not found: {path}"}
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            if old not in content:
                return {"error": f"Text '{old}' not found in file"}
            new_content = content.replace(old, new)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(new_content)
            return {"success": True, "path": str(file_path.absolute())}
        except Exception as e:
            return {"error": f"Failed to edit file: {str(e)}"}


class ListDirTool(Tool):
    """Tool for listing directory contents."""

    @property
    def name(self) -> str:
        return "list_dir"

    @property
    def description(self) -> str:
        return "List contents of a directory."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to the directory"
                }
            },
            "required": ["path"]
        }

    def execute(self, path: str, **kwargs) -> Any:
        dir_path = Path(path)
        if not dir_path.exists():
            return {"error": f"Directory not found: {path}"}
        if not dir_path.is_dir():
            return {"error": f"Not a directory: {path}"}
        try:
            items = []
            for item in sorted(dir_path.iterdir()):
                items.append({
                    "name": item.name,
                    "type": "dir" if item.is_dir() else "file"
                })
            return items
        except Exception as e:
            return {"error": f"Failed to list directory: {str(e)}"}


def get_file_tools() -> list[Tool]:
    """Get all file operation tools."""
    return [
        ReadFileTool(),
        WriteFileTool(),
        EditFileTool(),
        ListDirTool()
    ]
