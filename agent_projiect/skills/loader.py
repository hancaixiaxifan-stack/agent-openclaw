"""Loader for Markdown-based skill configurations."""
import re
from pathlib import Path
from typing import Any
from skills.base import Skill, MarkdownSkill, MarkdownSkillConfig


class SkillLoader:
    """Loads skill configurations from Markdown files.

    Supports two formats:
    1. Single .md files in the directory
    2. Skill folders containing SKILL.md (or folder-name.md) with配套文件
    """

    def __init__(self, *dirs: str):
        """Initialize with one or more directories to load skills from.

        Args:
            *dirs: Directories to scan for skill files/folders
        """
        self.directories = [Path(d) for d in dirs]

    def load_all(self) -> list[Skill]:
        """Load all skills from all configured directories.

        Returns:
            List of loaded Skill instances
        """
        skills = []
        seen_names = set()

        for directory in self.directories:
            if not directory.exists():
                continue

            # 1. Load single .md files (legacy format)
            for md_file in directory.glob("*.md"):
                try:
                    skill = self.load_file(md_file)
                    if skill and skill.name not in seen_names:
                        skills.append(skill)
                        seen_names.add(skill.name)
                except Exception as e:
                    print(f"Warning: Failed to load skill from {md_file}: {e}")

            # 2. Load skill folders (new format)
            for folder in directory.iterdir():
                if not folder.is_dir():
                    continue

                # Skip hidden folders and __pycache__
                if folder.name.startswith(('.', '__')):
                    continue

                try:
                    skill = self.load_folder(folder)
                    if skill and skill.name not in seen_names:
                        skills.append(skill)
                        seen_names.add(skill.name)
                except Exception as e:
                    print(f"Warning: Failed to load skill from folder {folder}: {e}")

        return skills

    def load_file(self, file_path: Path) -> Skill | None:
        """Load a skill from a single Markdown file.

        Args:
            file_path: Path to the Markdown file

        Returns:
            Skill instance or None if invalid
        """
        content = file_path.read_text(encoding="utf-8")
        config = self._parse_markdown(content, file_path.stem, str(file_path.parent))

        if not config:
            return None

        return MarkdownSkill(config)

    def load_folder(self, folder_path: Path) -> Skill | None:
        """Load a skill from a folder containing SKILL.md.

        Supports:
        - SKILL.md (uppercase, preferred)
        - <folder-name>.md (lowercase fallback)
        - Any .md file if only one exists

        Args:
            folder_path: Path to the skill folder

        Returns:
            Skill instance or None if invalid
        """
        # Try SKILL.md first (uppercase)
        skill_file = folder_path / "SKILL.md"
        if not skill_file.exists():
            # Try folder-name.md (lowercase)
            skill_file = folder_path / f"{folder_path.name}.md"
        if not skill_file.exists():
            # Try any single .md file in the folder
            md_files = list(folder_path.glob("*.md"))
            if len(md_files) == 1:
                skill_file = md_files[0]
            elif len(md_files) > 1:
                print(f"Warning: Multiple .md files in {folder_path}, skipping")
                return None
            else:
                return None

        content = skill_file.read_text(encoding="utf-8")
        config = self._parse_markdown(content, folder_path.name, str(folder_path))

        if not config:
            return None

        return MarkdownSkill(config)

    def _parse_markdown(self, content: str, default_name: str, base_path: str = "") -> MarkdownSkillConfig | None:
        """Parse Markdown content into skill configuration.

        Expected format:
        ```markdown
        ---
        name: skill-name
        description: Short description
        trigger_keywords: keyword1, keyword2
        skip_keywords: skip1, skip2
        tools: read_file, write_file
        parameters:
          param1: description of param1
          param2: description of param2
        ---

        # Prompt Template

        Your prompt content here with {{user_input}} placeholders.

        ## Instructions

        More instructions...
        ```
        """
        # Extract frontmatter
        frontmatter_match = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)$', content, re.DOTALL)
        if not frontmatter_match:
            # No frontmatter, use entire content as prompt
            return MarkdownSkillConfig(
                name=default_name,
                description=f"Skill: {default_name}",
                prompt_template=content,
                base_path=base_path
            )

        frontmatter_str = frontmatter_match.group(1)
        prompt_template = frontmatter_match.group(2).strip()

        # Parse frontmatter (simple YAML-like parsing)
        frontmatter = self._parse_frontmatter(frontmatter_str)

        name = frontmatter.get("name", default_name)
        description = frontmatter.get("description", f"Skill: {name}")

        # Parse comma-separated lists
        trigger_keywords = self._parse_list(frontmatter.get("trigger_keywords", ""))
        skip_keywords = self._parse_list(frontmatter.get("skip_keywords", ""))
        required_tools = self._parse_list(frontmatter.get("tools", ""))

        # Parse parameters (simple key: description format)
        parameters: dict[str, str] = {}
        if "parameters" in frontmatter:
            params = frontmatter["parameters"]
            if isinstance(params, dict):
                parameters = params

        return MarkdownSkillConfig(
            name=name,
            description=description,
            trigger_keywords=trigger_keywords,
            skip_keywords=skip_keywords,
            required_tools=required_tools,
            prompt_template=prompt_template,
            parameters=parameters,
            base_path=base_path
        )

    def _parse_frontmatter(self, text: str) -> dict[str, Any]:
        """Simple YAML-like frontmatter parser."""
        result: dict[str, Any] = {}
        current_key: str | None = None
        current_value: list[str] = []

        for line in text.split('\n'):
            line = line.strip()
            if not line:
                continue

            # Check for key: value
            if ':' in line and not line.startswith('-'):
                if current_key:
                    result[current_key] = self._finalize_value(current_value)

                key, _, value = line.partition(':')
                current_key = key.strip()
                current_value = [value.strip()] if value.strip() else []

            elif line.startswith('- ') and current_key:
                # List item
                current_value.append(line[2:].strip())

            elif current_key:
                current_value.append(line)

        if current_key:
            result[current_key] = self._finalize_value(current_value)

        return result

    def _finalize_value(self, value_parts: list[str]) -> Any:
        """Convert parsed value parts to appropriate type."""
        if not value_parts:
            return ""
        if len(value_parts) == 1:
            return value_parts[0]
        return value_parts

    def _parse_list(self, text: str | list[str]) -> list[str]:
        """Parse comma-separated or newline-separated list."""
        if not text:
            return []
        if isinstance(text, list):
            return [item.strip() for item in text if item.strip()]
        return [item.strip() for item in text.split(',') if item.strip()]
