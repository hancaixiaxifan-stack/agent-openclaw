"""Directory operation tools."""
import os
import shutil
from pathlib import Path
from typing import Any

from tools.registry import Tool


class ChangeDirectoryTool(Tool):
    """Tool for changing the current working directory."""

    @property
    def name(self) -> str:
        return "change_directory"

    @property
    def description(self) -> str:
        return "Change the current working directory for the agent."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to change to"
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
            os.chdir(dir_path)
            return {"success": True, "cwd": os.getcwd()}
        except Exception as e:
            return {"error": f"Failed to change directory: {str(e)}"}


class GetcwdTool(Tool):
    """Tool for getting the current working directory."""

    @property
    def name(self) -> str:
        return "getcwd"

    @property
    def description(self) -> str:
        return "Get the current working directory."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {}
        }

    def execute(self, **kwargs) -> Any:
        return os.getcwd()


class MkdirTool(Tool):
    """Tool for creating directories."""

    @property
    def name(self) -> str:
        return "mkdir"

    @property
    def description(self) -> str:
        return "Create a new directory."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path of the directory to create"
                },
                "parents": {
                    "type": "boolean",
                    "description": "Create parent directories if needed (default: True)"
                }
            },
            "required": ["path"]
        }

    def execute(self, path: str, parents: bool = True, **kwargs) -> Any:
        dir_path = Path(path)
        try:
            dir_path.mkdir(parents=parents, exist_ok=False)
            return {"success": True, "path": str(dir_path.absolute())}
        except FileExistsError:
            return {"error": f"Directory already exists: {path}"}
        except Exception as e:
            return {"error": f"Failed to create directory: {str(e)}"}


class RmdirTool(Tool):
    """Tool for removing empty directories."""

    @property
    def name(self) -> str:
        return "rmdir"

    @property
    def description(self) -> str:
        return "Remove an empty directory."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path of the directory to remove"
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
            dir_path.rmdir()
            return {"success": True, "path": path}
        except OSError:
            return {"error": f"Directory not empty or cannot be removed: {path}"}
        except Exception as e:
            return {"error": f"Failed to remove directory: {str(e)}"}


class SearchFilesTool(Tool):
    """Tool for searching files by pattern."""

    @property
    def name(self) -> str:
        return "search_files"

    @property
    def description(self) -> str:
        return "Search for files matching a glob pattern."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "pattern": {
                    "type": "string",
                    "description": "Glob pattern to match (e.g., '*.py', '**/*.txt')"
                },
                "path": {
                    "type": "string",
                    "description": "Directory to search in (default: current directory)"
                }
            },
            "required": ["pattern"]
        }

    def execute(self, pattern: str, path: str = ".", **kwargs) -> Any:
        search_path = Path(path)
        if not search_path.exists():
            return {"error": f"Path not found: {path}"}
        try:
            matches = [str(p) for p in search_path.glob(pattern)]
            return {"matches": matches, "count": len(matches)}
        except Exception as e:
            return {"error": f"Failed to search files: {str(e)}"}


class GrepTool(Tool):
    """Tool for searching text in files."""

    @property
    def name(self) -> str:
        return "grep"

    @property
    def description(self) -> str:
        return "Search for text patterns in files."

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "pattern": {
                    "type": "string",
                    "description": "Text pattern to search for"
                },
                "path": {
                    "type": "string",
                    "description": "Directory or file to search in"
                },
                "recursive": {
                    "type": "boolean",
                    "description": "Search recursively in directories (default: True)"
                }
            },
            "required": ["pattern", "path"]
        }

    def execute(self, pattern: str, path: str = ".", recursive: bool = True, **kwargs) -> Any:
        search_path = Path(path)
        if not search_path.exists():
            return {"error": f"Path not found: {path}"}
        try:
            results = []
            if search_path.is_file():
                files_to_search = [search_path]
            elif recursive:
                files_to_search = search_path.rglob("*")
            else:
                files_to_search = search_path.glob("*")
            for file_path in files_to_search:
                if file_path.is_file():
                    try:
                        with open(file_path, "r", encoding="utf-8") as f:
                            for line_num, line in enumerate(f, 1):
                                if pattern in line:
                                    results.append({
                                        "file": str(file_path),
                                        "line": line_num,
                                        "content": line.rstrip()
                                    })
                    except (UnicodeDecodeError, PermissionError):
                        continue
            return {"results": results, "count": len(results)}
        except Exception as e:
            return {"error": f"Failed to grep: {str(e)}"}


def get_dir_tools() -> list[Tool]:
    """Get all directory operation tools."""
    return [
        ChangeDirectoryTool(),
        GetcwdTool(),
        MkdirTool(),
        RmdirTool(),
        SearchFilesTool(),
        GrepTool()
    ]
