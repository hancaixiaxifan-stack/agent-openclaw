"""Base skill interface and implementation."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class MarkdownSkillConfig:
    """Configuration loaded from Markdown file."""
    name: str
    description: str
    trigger_keywords: list[str] = field(default_factory=list)
    skip_keywords: list[str] = field(default_factory=list)
    required_tools: list[str] = field(default_factory=list)
    prompt_template: str = ""
    parameters: dict = field(default_factory=dict)
    base_path: str = ""  # Skill 文件夹路径，用于引用配套文件


class Skill(ABC):
    """Abstract base class for all skills."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Skill name, used for slash command."""
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        """Skill description for help text."""
        pass

    @property
    def trigger_keywords(self) -> list[str]:
        """Keywords that can auto-trigger this skill. Override for auto-trigger."""
        return []

    @property
    def skip_keywords(self) -> list[str]:
        """Keywords that should skip this skill. Override to customize."""
        return []

    @property
    def required_tools(self) -> list[str]:
        """Tool names required by this skill."""
        return []

    @abstractmethod
    def build_prompt(self, user_input: str, **kwargs) -> str:
        """Build the system prompt injection for this skill.

        Args:
            user_input: The original user input
            **kwargs: Additional context parameters

        Returns:
            Prompt string to inject into conversation
        """
        pass

    def should_trigger(self, user_input: str) -> bool:
        """Check if this skill should auto-trigger based on user input.

        Args:
            user_input: The user's input text

        Returns:
            True if skill should trigger
        """
        if not self.trigger_keywords:
            return False

        input_lower = user_input.lower()

        # Check skip keywords first
        for keyword in self.skip_keywords:
            if keyword.lower() in input_lower:
                return False

        # Check trigger keywords
        for keyword in self.trigger_keywords:
            if keyword.lower() in input_lower:
                return True

        return False

    def parse_args(self, args_str: str) -> dict[str, Any]:
        """Parse arguments from slash command.

        Args:
            args_str: Argument string after skill name

        Returns:
            Dictionary of parsed arguments
        """
        if not args_str.strip():
            return {}

        args: dict[str, Any] = {}
        positional = []

        for part in args_str.split():
            if "=" in part:
                key, value = part.split("=", 1)
                args[key.strip()] = value.strip()
            else:
                positional.append(part)

        if positional:
            args["_positional"] = positional

        return args


class MarkdownSkill(Skill):
    """Skill implementation based on Markdown configuration."""

    def __init__(self, config: MarkdownSkillConfig):
        self._config = config

    @property
    def name(self) -> str:
        return self._config.name

    @property
    def description(self) -> str:
        return self._config.description

    @property
    def trigger_keywords(self) -> list[str]:
        return self._config.trigger_keywords

    @property
    def skip_keywords(self) -> list[str]:
        return self._config.skip_keywords

    @property
    def required_tools(self) -> list[str]:
        return self._config.required_tools

    @property
    def base_path(self) -> str:
        """Base path of the skill folder for referencing配套文件."""
        return self._config.base_path

    def build_prompt(self, user_input: str, **kwargs) -> str:
        """Build prompt from template with variable substitution."""
        prompt = self._config.prompt_template

        # Replace placeholders
        prompt = prompt.replace("{{user_input}}", user_input)
        prompt = prompt.replace("{{base_path}}", self._config.base_path)
        for key, value in kwargs.items():
            prompt = prompt.replace(f"{{{{{key}}}}}", str(value))

        return prompt
