"""Skill registry for managing available skills."""
from typing import Optional
from skills.base import Skill


class SkillRegistry:
    """Registry for managing available skills."""

    def __init__(self):
        self._skills: dict[str, Skill] = {}
        self._command_prefix = "/"

    def register(self, skill: Skill) -> None:
        """Register a skill.

        Args:
            skill: Skill instance to register
        """
        self._skills[skill.name] = skill

    def get_skill(self, name: str) -> Optional[Skill]:
        """Get a skill by name.

        Args:
            name: Skill name (without prefix)

        Returns:
            Skill instance or None
        """
        return self._skills.get(name)

    def list_skills(self) -> list[Skill]:
        """List all registered skills."""
        return list(self._skills.values())

    def find_skill_by_command(self, user_input: str) -> tuple[Skill, str] | None:
        """Parse slash command and find matching skill.

        Args:
            user_input: User input starting with /

        Returns:
            Tuple of (Skill, args_string) or None
        """
        if not user_input.startswith(self._command_prefix):
            return None

        # Parse: /skill-name arg1 arg2 ...
        parts = user_input[len(self._command_prefix):].split(None, 1)
        if not parts:
            return None

        skill_name = parts[0]
        args_str = parts[1] if len(parts) > 1 else ""

        skill = self.get_skill(skill_name)
        if skill:
            return (skill, args_str)

        return None

    def find_skill_by_trigger(self, user_input: str) -> Skill | None:
        """Find skill that should auto-trigger based on user input.

        Args:
            user_input: User input text

        Returns:
            Matching Skill or None
        """
        for skill in self._skills.values():
            if skill.should_trigger(user_input):
                return skill
        return None

    def get_skill_names(self) -> list[str]:
        """Get list of all skill names."""
        return list(self._skills.keys())
