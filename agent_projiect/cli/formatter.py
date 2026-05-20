"""Output formatting for CLI."""
from datetime import datetime
from typing import Any


class OutputFormatter:
    """Formats CLI output."""

    @staticmethod
    def format_session_list(sessions: list) -> str:
        """Format list of sessions for display."""
        if not sessions:
            return "No sessions found."

        lines = ["Sessions:", "-" * 60]
        for s in sessions:
            created = datetime.fromtimestamp(s.created_at).strftime("%Y-%m-%d %H:%M")
            updated = datetime.fromtimestamp(s.updated_at).strftime("%Y-%m-%d %H:%M")
            lines.append(f"  {s.session_id[:8]}... | Created: {created} | Updated: {updated}")
            lines.append(f"    Project: {s.project_path}")
            lines.append(f"    Messages: {len(s.messages)}")
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def format_result(result: Any) -> str:
        """Format tool/agent result for display."""
        if isinstance(result, dict):
            if "error" in result:
                return f"[Error] {result['error']}"
            if "success" in result:
                return f"[OK] {result.get('path', result.get('cwd', 'Done'))}"
            return str(result)
        if isinstance(result, list):
            if not result:
                return "[]"
            return "\n".join(f"  - {item}" for item in result[:20]) + (f"\n  ... ({len(result)} total)" if len(result) > 20 else "")
        return str(result)

    @staticmethod
    def format_welcome(project_path: str) -> str:
        """Format welcome message."""
        return f"""Project Class Agent
Working directory: {project_path}

Commands:
  \\sessions - List all sessions
  \\switch <id> - Switch to another session
  \\skills - List all available skills
  \\memories - List long-term memory files
  \\clear - Clear screen
  \\exit - Exit and save session

Skill Commands:
  /<skill-name> [args] - Invoke a skill
  Example: /code-review agent/core.py

Ready. Type your request or a command.
"""

    @staticmethod
    def format_prompt(session_id: str) -> str:
        """Format input prompt."""
        return f"[{session_id[:8]}]> "

    @staticmethod
    def format_skill_list(skills: list) -> str:
        """Format list of skills for display."""
        if not skills:
            return "No skills available."

        lines = ["Available Skills:", "-" * 60]
        for skill in skills:
            lines.append(f"  /{skill.name}")
            lines.append(f"    {skill.description}")
            if skill.trigger_keywords:
                lines.append(f"    Auto-triggers on: {', '.join(skill.trigger_keywords)}")
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def format_memory_list(memories: dict) -> str:
        """Format list of memory files for display."""
        files = memories.get("files", [])
        if not files:
            return "No memory files found. Use the agent to create memories."

        lines = ["Long-term Memory Files:", "-" * 60]
        for f in files:
            size = f.get("size", 0)
            size_str = f"{size} B" if size < 1024 else f"{size / 1024:.1f} KB"
            lines.append(f"  {f['path']} ({size_str})")
        lines.append("")
        lines.append(f"Total: {len(files)} file(s)")

        return "\n".join(lines)
