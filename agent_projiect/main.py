"""Main entry point for the agent CLI."""
import argparse
import os
import sys

# Add agent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agent.session import SessionManager
from agent.types import AgentConfig
from cli.interactive import InteractiveCLI
from cli.formatter import OutputFormatter
from config import load_config


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="Project Class Agent CLI")

    parser.add_argument(
        "--session",
        type=str,
        default=None,
        help="Session ID to resume (omit for new session)"
    )
    parser.add_argument(
        "--project",
        type=str,
        default=None,
        help="Project working directory"
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="LLM model name"
    )
    parser.add_argument(
        "--list-sessions",
        action="store_true",
        help="List all sessions and exit"
    )
    parser.add_argument(
        "--delete-session",
        type=str,
        metavar="SESSION_ID",
        help="Delete a session and exit"
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to config file"
    )

    return parser.parse_args()


def main() -> None:
    """Main entry point."""
    args = parse_args()

    # Load config
    config_data = load_config(args.config)

    # Build agent config
    agent_config = AgentConfig(
        project_path=args.project or config_data.project_class or os.getcwd(),
        api_key=config_data.llm.api_key,
        model=args.model or config_data.llm.model,
        base_url=config_data.llm.base_url,
        temperature=config_data.llm.temperature,
        max_tokens=config_data.llm.max_tokens,
        max_iterations=config_data.agent.max_iterations,
        tool_timeout=config_data.agent.tool_timeout,
        session_dir=config_data.agent.session_dir
    )

    session_dir = os.path.join(agent_config.project_path, agent_config.session_dir)
    session_manager = SessionManager(session_dir)

    # Handle list sessions
    if args.list_sessions:
        sessions = session_manager.list_sessions()
        print(OutputFormatter.format_session_list(sessions))
        return

    # Handle delete session
    if args.delete_session:
        if session_manager.delete_session(args.delete_session):
            print(f"Deleted session: {args.delete_session}")
        else:
            print(f"Session not found: {args.delete_session}")
        return

    # Change to project directory
    if os.path.isdir(agent_config.project_path):
        os.chdir(agent_config.project_path)

    # Run interactive CLI
    cli = InteractiveCLI(agent_config, args.session)
    cli.run()


if __name__ == "__main__":
    main()
