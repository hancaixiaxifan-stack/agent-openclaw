"""Interactive CLI for the agent."""
import os
import sys
from typing import Optional

from agent.core import Agent, create_agent
from agent.session import SessionManager
from agent.types import AgentConfig
from cli.formatter import OutputFormatter


class InteractiveCLI:
    """Interactive command-line interface."""

    def __init__(self, config: AgentConfig, session_id: str | None = None):
        self.config = config
        self.session_manager = SessionManager(
            os.path.join(config.project_path, config.session_dir)
        )
        self.session = self.session_manager.get_or_create_session(
            session_id, config.project_path
        )
        self.agent = create_agent(config, self.session)
        self.formatter = OutputFormatter()

    def run(self) -> None:
        """Run the interactive loop."""
        print(self.formatter.format_welcome(self.config.project_path))

        while True:
            try:
                user_input = input(self.formatter.format_prompt(self.session.session_id)).strip()
            except (EOFError, KeyboardInterrupt):
                print("\nExiting...")
                break

            if not user_input:
                continue

            # Handle special commands
            if self._handle_command(user_input):
                continue

            # Handle skill commands (/skill-name)
            if user_input.startswith("/"):
                if self._handle_skill_command(user_input):
                    continue

            # Run agent
            response = self.agent.run(user_input)
            print(f"\n{response}\n")

            # Refresh session from storage
            self.session = self.session_manager.load_session(self.session.session_id)

    def _handle_command(self, user_input: str) -> bool:
        """Handle special CLI commands. Returns True if handled."""
        if user_input.lower() in ("exit", "quit", "q"):
            print("Saving session...")
            self.session_manager.save_session(self.session)
            print("Goodbye!")
            sys.exit(0)

        if user_input.lower() == "\\clear":
            os.system("cls" if os.name == "nt" else "clear")
            return True

        if user_input.lower() == "\\sessions":
            sessions = self.session_manager.list_sessions()
            print(self.formatter.format_session_list(sessions))
            return True

        if user_input.lower().startswith("\\switch "):
            new_id = user_input[8:].strip()
            self.session = self.session_manager.load_session(new_id)
            if not self.session:
                print(f"Session not found: {new_id}")
                self.session = self.session_manager.get_or_create_session(None, self.config.project_path)
            self.agent = create_agent(self.config, self.session)
            print(f"Switched to session: {self.session.session_id[:8]}...")
            return True

        # 列出所有可用 Skill
        if user_input.lower() == "\\skills":
            skills = self.agent.skills.list_skills()
            print(self.formatter.format_skill_list(skills))
            return True

        # 列出长期记忆文件
        if user_input.lower() == "\\memories":
            memories = self.agent.memory_manager.list_files()
            print(self.formatter.format_memory_list(memories))
            return True

        return False

    def _handle_skill_command(self, user_input: str) -> bool:
        """Handle skill slash commands.

        Args:
            user_input: User input starting with /

        Returns:
            True if handled, False otherwise
        """
        # 解析命令
        result = self.agent.skills.find_skill_by_command(user_input)
        if not result:
            print(f"Unknown command: {user_input}")
            print("Use \\skills to list available skills.")
            return True

        # 执行 Skill
        response = self.agent.run(user_input)
        print(f"\n{response}\n")

        # 刷新 session
        self.session = self.session_manager.load_session(self.session.session_id)
        return True
